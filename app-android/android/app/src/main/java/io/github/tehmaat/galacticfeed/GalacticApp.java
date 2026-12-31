package io.github.tehmaat.galacticfeed;

import android.app.Application;

/** Firebase va preparato prima di tutto il resto: un segnale può far partire il processo senza aprire l'app. */
public class GalacticApp extends Application {

    @Override
    public void onCreate() {
        super.onCreate();
        Fcm.start(this);
    }
}
