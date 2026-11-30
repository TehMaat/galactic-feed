package io.github.tehmaat.galacticfeed;

import android.os.Bundle;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebView;
import androidx.appcompat.app.AlertDialog;
import com.getcapacitor.BridgeActivity;
import com.getcapacitor.BridgeWebViewClient;
import com.getcapacitor.CapConfig;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * Guscio di Galactic Feed (#99).
 *
 * Senza un server salvato mostra la schermata locale (www/index.html) per sceglierlo.
 * Con un server salvato carica l'interfaccia direttamente da lì: si aggiorna con l'immagine Docker
 * e i plugin nativi funzionano su quell'origine. I link verso altri siti (per esempio il provider
 * OIDC) restano nell'app, per non perdere il ritorno dal login.
 */
public class MainActivity extends BridgeActivity {

    private AlertDialog errorDialog;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        registerPlugin(ServerPlugin.class);
        registerPlugin(ColorsPlugin.class);
        String server = ServerStore.get(this);
        if (server != null) {
            config = new CapConfig.Builder(this)
                .setServerUrl(server)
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

    /** Il server non risponde o dà un errore sulla pagina principale: riprova o cambia server. */
    private void showServerError(String detail) {
        runOnUiThread(() -> {
            if (isFinishing() || (errorDialog != null && errorDialog.isShowing())) return;
            errorDialog = new AlertDialog.Builder(this)
                .setTitle(R.string.server_error_title)
                .setMessage(getString(R.string.server_error_message, ServerStore.get(this), detail))
                .setCancelable(false)
                .setPositiveButton(R.string.server_error_retry, (d, w) -> bridge.getWebView().loadUrl(ServerStore.get(this)))
                .setNegativeButton(R.string.server_change, (d, w) -> {
                    ServerStore.clear(this);
                    recreate();
                })
                .show();
        });
    }

    private class ServerWebViewClient extends BridgeWebViewClient {

        ServerWebViewClient() {
            super(bridge);
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
            super.onReceivedError(view, request, error);
            if (request.isForMainFrame()) showServerError(String.valueOf(error.getDescription()));
        }

        @Override
        public void onReceivedHttpError(WebView view, WebResourceRequest request, WebResourceResponse response) {
            super.onReceivedHttpError(view, request, response);
            if (request.isForMainFrame() && response.getStatusCode() >= 500) {
                showServerError("HTTP " + response.getStatusCode());
            }
        }
    }
}
