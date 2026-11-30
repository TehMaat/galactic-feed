package io.github.tehmaat.galacticfeed;

import android.content.Context;
import android.os.Build;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

/**
 * Plugin «GalacticColors» (#99): il colore d'accento di Material You (Android 12 e successivi),
 * che le pagine web non possono leggere. Dalla pagina: window.Capacitor.Plugins.GalacticColors.accent()
 * dà { light, dark } in esadecimale, oppure un oggetto vuoto sui telefoni più vecchi.
 */
@CapacitorPlugin(name = "GalacticColors")
public class ColorsPlugin extends Plugin {

    @PluginMethod
    public void accent(PluginCall call) {
        JSObject result = new JSObject();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            Context context = getContext();
            // Le tonalità che Material 3 usa per il colore principale: 40 sul chiaro, 80 sullo scuro.
            result.put("light", hex(context.getColor(android.R.color.system_accent1_600)));
            result.put("dark", hex(context.getColor(android.R.color.system_accent1_200)));
        }
        call.resolve(result);
    }

    private static String hex(int color) {
        return String.format("#%06X", color & 0xFFFFFF);
    }
}
