package io.github.tehmaat.galacticfeed;

import android.content.Intent;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Bundle;
import android.util.Base64;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebView;
import com.getcapacitor.BridgeActivity;
import com.getcapacitor.BridgeWebViewClient;
import com.getcapacitor.CapConfig;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * Guscio di Galactic Feed (#99).
 *
 * Senza un server salvato mostra la schermata locale (www/index.html) per sceglierlo.
 * Con un server salvato carica l'interfaccia direttamente da lì: si aggiorna con l'immagine Docker
 * e i plugin nativi funzionano su quell'origine. L'accesso con il provider si fa nel browser del
 * telefono (LoginPlugin); se l'amministratore lo spegne resta nell'app, quindi i link verso altri
 * siti restano qui, per non perdere il ritorno dal login.
 */
public class MainActivity extends BridgeActivity {

    /** I pulsanti della pagina «Segnale perso»: galacticfeed-app://retry e galacticfeed-app://change. */
    private static final String ACTION_SCHEME = "galacticfeed-app";
    /** L'indirizzo finto della pagina d'errore: non è il server, così i suoi errori non si confondono. */
    private static final String ERROR_BASE = "https://galactic-feed.invalid/";
    /** Secondi prima del nuovo tentativo automatico, uno per tentativo (poi resta l'ultimo). */
    private static final int[] RETRY_DELAYS = { 5, 10, 20, 30 };

    private boolean failed;
    private boolean showingError;
    private int attempts;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        registerPlugin(ServerPlugin.class);
        registerPlugin(ColorsPlugin.class);
        registerPlugin(PushPlugin.class);
        registerPlugin(LoginPlugin.class);
        String server = ServerStore.get(this);
        if (server != null) {
            config = new CapConfig.Builder(this)
                .setServerUrl(server)
                .setStartPath(startPath(savedInstanceState))
                .setAllowNavigation(new String[] { "*" })
                .setResolveServiceWorkerRequests(false)
                .setAppendedUserAgentString("GalacticFeedAndroid/" + BuildConfig.VERSION_NAME)
                .setPluginsConfiguration(pluginsConfig())
                .create();
        }
        super.onCreate(savedInstanceState);
        if (server != null && bridge != null) {
            bridge.setWebViewClient(new ServerWebViewClient());
        }
    }

    /**
     * Aperta da una notifica l'app parte da quella notizia; aperta dal ritorno del login ne tiene l'esito.
     * Android ridà lo stesso intent quando ricrea l'activity o la riapre dalle app recenti: lì non vale più.
     */
    private String startPath(Bundle saved) {
        Intent intent = getIntent();
        String path = null;
        if (saved == null && (intent.getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) == 0) {
            path = notificationPath(intent);
            LoginPlugin.accept(intent.getData());
        }
        intent.removeExtra(PushCheck.EXTRA_PATH);
        intent.setData(null);
        return path;
    }

    /** Il percorso della notifica toccata, o null. L'activity è pubblica: si accettano solo percorsi del server. */
    private static String notificationPath(Intent intent) {
        String path = intent.getStringExtra(PushCheck.EXTRA_PATH);
        return path != null && path.startsWith("/") && !path.startsWith("//") && !path.contains("\\") ? path : null;
    }

    /** App già aperta: il ritorno dal login, o il tocco su una notifica. */
    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        String server = ServerStore.get(this);
        if (server == null || bridge == null) return;
        if (LoginPlugin.accept(intent.getData())) {
            bridge.triggerWindowJSEvent("galacticlogin");
            return;
        }
        String path = notificationPath(intent);
        if (path != null) bridge.getWebView().loadUrl(server + path);
    }

    private static JSONObject pluginsConfig() {
        try {
            return new JSONObject().put(
                "SystemBars",
                new JSONObject().put("insetsHandling", "css").put("initialViewportFitValueHint", "cover")
            );
        } catch (JSONException e) {
            return new JSONObject();
        }
    }

    /**
     * Il server non risponde o dà un errore sulla pagina principale (#141): al posto della pagina
     * d'errore della WebView si mostra «Segnale perso» (res/raw/server_error.html), nello stile
     * dell'app, con Riprova, Cambia server e un nuovo tentativo da solo (5, 10, 20, poi 30 secondi).
     */
    private void showServerError() {
        WebView view = bridge.getWebView();
        String server = ServerStore.get(this);
        if (server == null || isFinishing()) return;
        int delay = RETRY_DELAYS[Math.min(attempts, RETRY_DELAYS.length - 1)];
        attempts++;
        String html;
        try {
            html = raw(R.raw.server_error)
                .replace("{{lang}}", getString(R.string.server_error_lang))
                .replace("{{title}}", html(getString(R.string.server_error_title)))
                .replace("{{subtitle}}", html(getString(R.string.server_error_subtitle)))
                .replace("{{label}}", html(getString(R.string.server_error_label)))
                .replace("{{server}}", html(server.replaceFirst("^https?://", "")))
                .replace("{{text}}", html(getString(R.string.server_error_message)))
                .replace("{{retry}}", html(getString(R.string.server_error_retry)))
                .replace("{{change}}", html(getString(R.string.server_change)))
                .replace("{{auto_one}}", js(getString(R.string.server_error_auto_one)))
                .replace("{{auto_many}}", js(getString(R.string.server_error_auto_many)))
                .replace("{{auto_now}}", js(getString(R.string.server_error_auto_now)))
                .replace("{{version}}", html(BuildConfig.VERSION_NAME))
                .replace("{{delay}}", String.valueOf(delay))
                .replace("{{font_display}}", base64(R.raw.font_display))
                .replace("{{font_italic}}", base64(R.raw.font_italic));
        } catch (IOException e) {
            html = "<p>" + html(getString(R.string.server_error_title)) + "</p>";
        }
        showingError = true;
        view.loadDataWithBaseURL(ERROR_BASE, html, "text/html", "utf-8", null);
    }

    private byte[] rawBytes(int id) throws IOException {
        try (InputStream in = getResources().openRawResource(id); ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            byte[] buf = new byte[16384];
            int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            return out.toByteArray();
        }
    }

    private String raw(int id) throws IOException {
        return new String(rawBytes(id), StandardCharsets.UTF_8);
    }

    private String base64(int id) throws IOException {
        return Base64.encodeToString(rawBytes(id), Base64.NO_WRAP);
    }

    private static String html(String text) {
        return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\"", "&quot;").replace("'", "&#39;");
    }

    private static String js(String text) {
        return text.replace("\\", "\\\\").replace("\"", "\\\"").replace("<", "\\u003c").replace("\n", " ");
    }

    private class ServerWebViewClient extends BridgeWebViewClient {

        ServerWebViewClient() {
            super(bridge);
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            Uri url = request.getUrl();
            if (ACTION_SCHEME.equals(url.getScheme())) {
                // I pulsanti della pagina d'errore valgono solo mentre è aperta.
                if (showingError) {
                    if ("change".equals(url.getHost())) {
                        PushCheck.stop(MainActivity.this);
                        ServerStore.clear(MainActivity.this);
                        recreate();
                    } else {
                        retry();
                    }
                }
                return true;
            }
            return super.shouldOverrideUrlLoading(view, request);
        }

        @Override
        public void onPageStarted(WebView view, String url, Bitmap favicon) {
            super.onPageStarted(view, url, favicon);
            if (!isErrorPage(url)) failed = false;
        }

        @Override
        public void onPageFinished(WebView view, String url) {
            super.onPageFinished(view, url);
            if (isErrorPage(url)) return;
            if (failed) {
                showServerError();
            } else {
                attempts = 0;
                showingError = false;
            }
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
            super.onReceivedError(view, request, error);
            if (request.isForMainFrame()) failed = true;
        }

        @Override
        public void onReceivedHttpError(WebView view, WebResourceRequest request, WebResourceResponse response) {
            super.onReceivedHttpError(view, request, response);
            if (request.isForMainFrame() && response.getStatusCode() >= 500) failed = true;
        }
    }

    /** La pagina d'errore stessa (a seconda della versione della WebView l'indirizzo è la base o about:blank). */
    private static boolean isErrorPage(String url) {
        return url == null || url.startsWith(ERROR_BASE) || url.startsWith("about:") || url.startsWith("data:");
    }

    private void retry() {
        String server = ServerStore.get(this);
        if (server != null) bridge.getWebView().loadUrl(server);
    }
}
