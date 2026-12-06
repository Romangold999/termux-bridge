from pathlib import Path
root=Path.home()/"renovation-master-fix-0.2.9"
p=root/"android/src/ru/romgold/renovationmaster/MainActivity.java";s=p.read_text()
s=s.replace("import android.webkit.WebViewClient;","""import android.webkit.WebViewClient;
import android.webkit.JavascriptInterface;
import android.util.Base64;
import android.database.Cursor;
import android.provider.OpenableColumns;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.util.UUID;""")
s=s.replace("private static final int FILE_CHOOSER_REQUEST = 4107;","private static final int FILE_CHOOSER_REQUEST = 4107;\n    private static final String PENDING_FILES_DIR = \"pending_webview_uploads\";")
s=s.replace("        webView.setWebChromeClient(new WebChromeClient() {","        webView.addJavascriptInterface(new NativePendingFilesBridge(), \"RenovationNativeFiles\");\n\n        webView.setWebChromeClient(new WebChromeClient() {")
s=s.replace("                    intent.addCategory(Intent.CATEGORY_OPENABLE);","                    intent.addCategory(Intent.CATEGORY_OPENABLE);\n                    intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);",1)
old="""            ValueCallback<Uri[]> callback = uploadCallback;
            uploadCallback = null;
            callback.onReceiveValue(results);"""
new="""            ValueCallback<Uri[]> callback = uploadCallback;
            uploadCallback = null;
            if (callback != null) {
                callback.onReceiveValue(results);
            } else if (results != null && results.length > 0) {
                // Activity may have been recreated while Android's picker was open.
                persistPendingFiles(results);
            }"""
if s.count(old)!=1: raise SystemExit("native callback mismatch")
s=s.replace(old,new)
marker="""    @Override
    protected void onSaveInstanceState(Bundle outState) {"""
insert=r'''    private File pendingFilesDirectory() {
        File dir = new File(getFilesDir(), PENDING_FILES_DIR);
        if (!dir.exists()) dir.mkdirs();
        return dir;
    }

    private String displayName(Uri uri) {
        Cursor cursor = null;
        try {
            cursor = getContentResolver().query(uri, null, null, null, null);
            if (cursor != null && cursor.moveToFirst()) {
                int column = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                if (column >= 0) return cursor.getString(column);
            }
        } catch (Exception ignored) {
        } finally {
            if (cursor != null) cursor.close();
        }
        String fallback = uri.getLastPathSegment();
        return fallback == null ? "photo" : fallback;
    }

    private void persistPendingFiles(Uri[] uris) {
        File dir = pendingFilesDirectory();
        File[] previous = dir.listFiles();
        if (previous != null) for (File file : previous) file.delete();
        JSONArray metadata = new JSONArray();
        for (Uri uri : uris) {
            if (uri == null) continue;
            String id = UUID.randomUUID().toString().replace("-", "");
            String name = displayName(uri);
            String mime = getContentResolver().getType(uri);
            if (mime == null || mime.isEmpty()) mime = "application/octet-stream";
            File target = new File(dir, id);
            long total = 0;
            try (InputStream input = getContentResolver().openInputStream(uri);
                 FileOutputStream output = new FileOutputStream(target)) {
                if (input == null) throw new IllegalStateException("Cannot open selected file");
                byte[] buffer = new byte[64 * 1024];
                int count;
                while ((count = input.read(buffer)) != -1) {
                    total += count;
                    if (total > 25L * 1024L * 1024L) throw new IllegalStateException("Selected file exceeds 25 MB");
                    output.write(buffer, 0, count);
                }
                JSONObject item = new JSONObject();
                item.put("id", id);
                item.put("name", name);
                item.put("type", mime);
                item.put("size", total);
                item.put("lastModified", System.currentTimeMillis());
                metadata.put(item);
            } catch (Exception error) {
                target.delete();
                android.util.Log.e("RenovationMaster", "Could not preserve selected file " + name, error);
            }
        }
        try (FileOutputStream output = new FileOutputStream(new File(dir, "index.json"))) {
            output.write(metadata.toString().getBytes("UTF-8"));
        } catch (Exception error) {
            android.util.Log.e("RenovationMaster", "Could not save pending file index", error);
        }
    }

    private byte[] readFileBytes(File file) throws Exception {
        try (FileInputStream input = new FileInputStream(file);
             ByteArrayOutputStream output = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[64 * 1024];
            int count;
            while ((count = input.read(buffer)) != -1) output.write(buffer, 0, count);
            return output.toByteArray();
        }
    }

    private class NativePendingFilesBridge {
        @JavascriptInterface
        public String getPendingFiles() {
            File index = new File(pendingFilesDirectory(), "index.json");
            if (!index.isFile()) return "[]";
            try {
                return new String(readFileBytes(index), "UTF-8");
            } catch (Exception error) {
                android.util.Log.e("RenovationMaster", "Could not read pending file index", error);
                return "[]";
            }
        }

        @JavascriptInterface
        public String readPendingFileBase64(String id) {
            if (id == null || !id.matches("[A-Za-z0-9]+")) return "";
            File file = new File(pendingFilesDirectory(), id);
            if (!file.isFile()) return "";
            try {
                return Base64.encodeToString(readFileBytes(file), Base64.NO_WRAP);
            } catch (Exception error) {
                android.util.Log.e("RenovationMaster", "Could not read pending file", error);
                return "";
            }
        }

        @JavascriptInterface
        public void clearPendingFiles() {
            File[] files = pendingFilesDirectory().listFiles();
            if (files != null) for (File file : files) file.delete();
        }
    }

'''
if s.count(marker)!=1: raise SystemExit("native insertion marker mismatch")
s=s.replace(marker,insert+marker)
s=s.replace("build=0.2.8","build=0.2.9")
p.write_text(s)
p=root/"android/AndroidManifest.xml";s=p.read_text()
s=s.replace('android:versionCode="14" android:versionName="0.2.8"','android:versionCode="15" android:versionName="0.2.9"')
s=s.replace('android:configChanges="orientation|screenSize|keyboardHidden"','android:configChanges="orientation|screenSize|smallestScreenSize|screenLayout|keyboardHidden|uiMode"')
p.write_text(s)
p=root/"tests/smoke.js";s=p.read_text()
a='assert(androidSource.includes("onSaveInstanceState(Bundle outState)"),"Android shell must save WebView state");'
b=a+'\nassert(androidSource.includes("RenovationNativeFiles")&&androidSource.includes("persistPendingFiles(results)"),"Android shell must preserve selected files if the Activity is recreated");'
if s.count(a)!=1: raise SystemExit("native smoke assertion mismatch")
s=s.replace(a,b);p.write_text(s)
print("NATIVE_PATCH_APPLIED")
