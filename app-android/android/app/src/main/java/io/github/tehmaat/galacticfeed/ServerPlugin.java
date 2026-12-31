package io.github.tehmaat.galacticfeed;

import android.net.Uri;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

/**
 * Plugin «GalacticServer»: legge, salva e toglie l'indirizzo del server.
 * Dalla pagina: window.Capacitor.Plugins.GalacticServer.get() / set({ url }) / reset().
 * set e reset riavviano l'app sul server nuovo (o sulla schermata per sceglierlo).
 */
@CapacitorPlugin(name = "GalacticServer")
public class ServerPlugin extends Plugin {

    @PluginMethod
    public void get(PluginCall call) {
        JSObject result = new JSObject();
        result.put("url", ServerStore.get(getContext()));
        result.put("last", ServerStore.last(getContext()));
        result.put("version", BuildConfig.VERSION_NAME);
        call.resolve(result);
    }

    @PluginMethod
    public void set(PluginCall call) {
        String url = call.getString("url", "");
        Uri uri = Uri.parse(url.trim());
        String scheme = uri.getScheme();
        if (uri.getHost() == null || uri.getHost().isEmpty() || !("https".equals(scheme) || "http".equals(scheme))) {
            call.reject("Indirizzo non valido: deve cominciare con https:// (o http://).");
            return;
        }
        String clean = uri.buildUpon().query(null).fragment(null).build().toString().replaceAll("/+$", "");
        PushCheck.stop(getContext());
        ServerStore.save(getContext(), clean);
        call.resolve();
        getActivity().runOnUiThread(() -> getActivity().recreate());
    }

    @PluginMethod
    public void reset(PluginCall call) {
        PushCheck.stop(getContext());
        ServerStore.clear(getContext());
        call.resolve();
        getActivity().runOnUiThread(() -> getActivity().recreate());
    }
}
