#!/usr/bin/env python3
import os,json,re,secrets,subprocess,shutil,base64,urllib.request,urllib.parse
HOME=os.path.expanduser("~")
ROOT=os.path.join(HOME,".config","termux-push-bridge")
APP=os.path.join(HOME,".local","share","termux-push-bridge")
BIN=os.path.join(HOME,".local","bin")
KEY=os.path.join(HOME,".ssh","termux-push-bridge_ed25519")
KNOWN=os.path.join(ROOT,"known_hosts")
CONFIG=os.path.join(ROOT,"config.json")
OLD=os.path.join(HOME,".config","termux-bridge","config.json")
HOSTKEY="proxy.tunnl.gg ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIN3HFkIcqgWI6Sa1E31KiUbcfcrX/5MZl4LnaQnUYL8K\n"
EXPECTED="SHA256:5uQ6VobmUpY4wyMmm5jnAwFtt3aX06WYDDM4ER+2WUw"
def die(s): raise SystemExit("ОШИБКА: "+s)
if not os.path.isfile(OLD):die("не найден существующий config.json резервного моста; он не изменялся.")
try:
 with open(OLD,encoding="utf-8") as f: old=json.load(f)
except Exception as e:die("не удалось прочитать старый config.json: "+str(e))
found=[]
pat=re.compile(r"^(github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{20,})$")
def walk(x):
 if isinstance(x,str) and pat.fullmatch(x):found.append(x)
 elif isinstance(x,dict):
  for v in x.values():walk(v)
 elif isinstance(x,list):
  for v in x:walk(v)
walk(old)
if len(set(found))!=1:die("не удалось однозначно обнаружить GitHub token в старой конфигурации. Токен не выводился.")
# Fetch the separate daemon from the isolated branch using the already-stored token.
api_url="https://api.github.com/repos/Romangold999/termux-bridge/contents/push-bridge/bridge.py?ref=push-bridge"
req=urllib.request.Request(api_url,headers={"Authorization":"Bearer "+list(set(found))[0],"Accept":"application/vnd.github+json","User-Agent":"Termux-Push-Bridge-Installer"})
try:
 with urllib.request.urlopen(req,timeout=25) as response: daemon_obj=json.loads(response.read().decode())
 daemon_source=base64.b64decode(daemon_obj["content"]).decode("utf-8")
 compile(daemon_source,"bridge.py","exec")
except Exception as e:die("не удалось скачать или проверить новый daemon: "+str(e))
for x in ("python","ssh","ssh-keygen","ssh-keyscan"):
 if shutil.which(x) is None:die("не найдена команда "+x)
os.makedirs(ROOT,mode=0o700,exist_ok=True);os.chmod(ROOT,0o700)
os.makedirs(APP,mode=0o700,exist_ok=True);os.chmod(APP,0o700)
daemon_path=os.path.join(APP,"bridge.py")
with open(daemon_path,"w",encoding="utf-8") as f:f.write(daemon_source)
os.chmod(daemon_path,0o700)
os.makedirs(BIN,exist_ok=True);os.makedirs(os.path.dirname(KEY),mode=0o700,exist_ok=True);os.chmod(os.path.dirname(KEY),0o700)
if not os.path.exists(KEY):
 p=subprocess.run(["ssh-keygen","-q","-t","ed25519","-N","","-f",KEY],capture_output=True,text=True)
 if p.returncode:die("ssh-keygen: "+p.stderr[-800:])
 os.chmod(KEY,0o600);os.chmod(KEY+".pub",0o644)
p=subprocess.run(["ssh-keygen","-lf","-","-E","sha256"],input=HOSTKEY,capture_output=True,text=True)
if EXPECTED not in p.stdout:die("отпечаток встроенного SSH host key не совпал; остановка.")
with open(KNOWN,"w",encoding="utf-8") as f:f.write(HOSTKEY)
os.chmod(KNOWN,0o600)
cfg={}
if os.path.exists(CONFIG):
 try:
  with open(CONFIG,encoding="utf-8") as f:cfg=json.load(f)
 except:cfg={}
cfg.update({"version":1,"repo":"Romangold999/termux-bridge","branch":"push-bridge","hmac_secret":cfg.get("hmac_secret") or secrets.token_hex(32),"ssh_key":KEY,"known_hosts":KNOWN,"tunnel_url":cfg.get("tunnel_url")})
tmp=CONFIG+".tmp"
with open(tmp,"w",encoding="utf-8") as f:json.dump(cfg,f,indent=2)
os.chmod(tmp,0o600);os.replace(tmp,CONFIG)
wrapper=r'''#!/usr/bin/env bash
APP="$HOME/.local/share/termux-push-bridge"
CFG="$HOME/.config/termux-push-bridge/config.json"
PID="$HOME/.config/termux-push-bridge/daemon.pid"
LOG="$HOME/.config/termux-push-bridge/bridge.log"
KEY="$HOME/.ssh/termux-push-bridge_ed25519"
KNOWN="$HOME/.config/termux-push-bridge/known_hosts"
if [ $# -eq 0 ]; then set -- status; fi
case "$1" in
 register)
   ssh -tt -i "$KEY" -o IdentitiesOnly=yes -o UserKnownHostsFile="$KNOWN" -o StrictHostKeyChecking=yes link@proxy.tunnl.gg
   ;;
 start)
   if [ -f "$PID" ] && kill -0 "$(cat "$PID")" 2>/dev/null; then echo "Push bridge уже запущен, PID $(cat "$PID")"; exit 0; fi
   command -v termux-wake-lock >/dev/null 2>&1 && termux-wake-lock
   nohup python "$APP/bridge.py" >> "$LOG" 2>&1 </dev/null &
   echo $! > "$PID"; chmod 600 "$PID"
   sleep 2
   if kill -0 "$(cat "$PID")" 2>/dev/null; then echo "Push bridge запущен. PID $(cat "$PID")"; else echo "Не удалось запустить. Лог:"; tail -n 35 "$LOG"; exit 1; fi
   ;;
 stop)
   if [ -f "$PID" ]; then kill -TERM "$(cat "$PID")" 2>/dev/null || true; rm -f "$PID"; fi
   command -v termux-wake-unlock >/dev/null 2>&1 && termux-wake-unlock
   echo "Команда остановки отправлена."
   ;;
 status)
   if [ -f "$PID" ] && kill -0 "$(cat "$PID")" 2>/dev/null; then echo "Push bridge: RUNNING (PID $(cat "$PID"))"; else echo "Push bridge: STOPPED"; fi
   python - "$CFG" <<'PY'
import json,sys
try:
 d=json.load(open(sys.argv[1]));print("Tunnel URL:",d.get("tunnel_url") or "ещё не получен")
except Exception:pass
PY
   ;;
 logs) tail -n 80 "$LOG" 2>/dev/null || echo "Лог пока пуст."
   ;;
 secret) python - "$CFG" <<'PY'
import json,sys
print(json.load(open(sys.argv[1]))["hmac_secret"])
PY
   ;;
 *) echo "Использование: pushbridge {register|start|stop|status|logs|secret}"; exit 2 ;;
esac
'''
launcher=os.path.join(BIN,"pushbridge")
with open(launcher,"w",encoding="utf-8") as f:f.write(wrapper)
os.chmod(launcher,0o700)
print("УСТАНОВКА PUSH BRIDGE ЗАВЕРШЕНА")
print("Старый bridge, его config.json, скрипт, launcher и корневые файлы GitHub не изменялись.")
print("Создан отдельный SSH-ключ:",KEY)
print("Отпечаток сервера tunnl.gg проверен:",EXPECTED)
print("Секрет для GitHub Actions (добавить как PUSH_BRIDGE_HMAC):")
print(cfg["hmac_secret"])
print("")
print("СЛЕДУЮЩИЙ ШАГ: выполните в Termux команду: pushbridge register")
print("Откройте ссылку, которую покажет SSH, и завершите бесплатную регистрацию ключа по email.")
print("После регистрации вернитесь сюда; затем запустим pushbridge start.")
print("Команда для статуса: pushbridge status")
