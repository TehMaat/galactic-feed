package io.github.tehmaat.galacticfeed;

import android.Manifest;
import android.os.Build;
import com.getcapacitor.JSObject;
import com.getcapacitor.PermissionState;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;

/**
 * Plugin «GalacticPush» (#99): accende e spegne le notifiche su questo telefono.
 * Dalla pagina: allow() chiede il permesso, enable({ device, token }) fa partire i controlli,
 * check() ne fa uno subito, disable() li ferma, read() toglie le notifiche quando non c'è altro da leggere.
 */
@CapacitorPlugin(
    name = "GalacticPush",
    permissions = @Permission(alias = "notifications", strings = { Manifest.permission.POST_NOTIFICATIONS })
)
public class PushPlugin extends Plugin {

    @PluginMethod
    public void status(PluginCall call) {
        call.resolve(state());
    }

    @PluginMethod
    public void allow(PluginCall call) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU && getPermissionState("notifications") != PermissionState.GRANTED) {
            requestPermissionForAlias("notifications", call, "allowed");
        } else {
            call.resolve(state());
        }
    }

    @PermissionCallback
    private void allowed(PluginCall call) {
        call.resolve(state());
    }

    @PluginMethod
    public void enable(PluginCall call) {
        String server = ServerStore.get(getContext());
        String token = call.getString("token");
        Integer device = call.getInt("device");
        if (server == null || token == null || device == null) {
            call.reject("Dati dell'iscrizione mancanti.");
            return;
        }
        PushStore.save(getContext(), server, device, token);
        PushCheck.channels(getContext());
        PushCheck.schedule(getContext());
        call.resolve(state());
    }

    @PluginMethod
    public void disable(PluginCall call) {
        PushCheck.stop(getContext());
        call.resolve();
    }

    @PluginMethod
    public void check(PluginCall call) {
        new Thread(() -> {
            try {
                PushCheck.run(getContext().getApplicationContext());
                call.resolve(state());
            } catch (Exception e) {
                call.reject(String.valueOf(e.getMessage()));
            }
        }).start();
    }

    @PluginMethod
    public void read(PluginCall call) {
        PushCheck.manager(getContext()).cancelAll();
        call.resolve();
    }

    private JSObject state() {
        JSObject result = new JSObject();
        result.put("on", PushStore.on(getContext()));
        result.put("allowed", PushCheck.allowed(getContext()));
        result.put("instant", PushStore.fcmToken(getContext()) != null);
        result.put("device", PushStore.device(getContext()));
        return result;
    }
}
