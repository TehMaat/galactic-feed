package io.github.tehmaat.galacticfeed;

import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

/**
 * Plugin «GalacticLogin» (#99): apre l'accesso con il provider nel browser del telefono, in una scheda
 * sopra l'app (Custom Tab), dove ci sono già gli accessi e le passkey dell'utente.
 * Il ritorno è il link galacticfeed://login?…: arriva alla pagina con take().
 */
@CapacitorPlugin(name = "GalacticLogin")
public class LoginPlugin extends Plugin {

    static final String SCHEME = "galacticfeed";
    static final String HOST = "login";
    /** L'esito tornato dal browser, finché la pagina non lo prende. */
    private static String result;

    @PluginMethod
    public void open(PluginCall call) {
        String server = ServerStore.get(getContext());
        String path = call.getString("path", "");
        // Solo l'accesso del proprio server: la pagina non può far aprire altro.
        if (server == null || !path.startsWith("/api/auth/oidc/start?")) {
            call.reject("Indirizzo non valido.");
            return;
        }
        Uri root = Uri.parse(server);
        Intent intent = new Intent(Intent.ACTION_VIEW, Uri.parse(root.getScheme() + "://" + root.getEncodedAuthority() + path));
        // Con questo extra i browser aprono una Custom Tab; quelli che non la conoscono una scheda normale.
        Bundle extras = new Bundle();
        extras.putBinder("android.support.customtabs.extra.SESSION", null);
        intent.putExtras(extras);
        try {
            getActivity().startActivity(intent);
            call.resolve();
        } catch (ActivityNotFoundException e) {
            call.reject("Nessun browser su questo telefono.");
        }
    }

    /** L'esito del login, una volta sola: { query } con code oppure oidc_error, o niente. */
    @PluginMethod
    public void take(PluginCall call) {
        JSObject data = new JSObject();
        synchronized (LoginPlugin.class) {
            if (result != null) data.put("query", result);
            result = null;
        }
        call.resolve(data);
    }

    /** true se il link è il ritorno dal login. */
    static boolean accept(Uri link) {
        if (link == null || !SCHEME.equals(link.getScheme()) || !HOST.equals(link.getHost())) return false;
        synchronized (LoginPlugin.class) {
            result = link.getEncodedQuery();
        }
        return true;
    }
}
