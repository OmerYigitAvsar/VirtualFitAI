package com.virtualfitai.media;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.os.Parcelable;
import android.widget.Toast;
import com.unity3d.player.UnityPlayer;
import java.io.File;

public class ShareActivity extends Activity {
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        Intent launch = getPackageManager().getLaunchIntentForPackage(getPackageName());
        Parcelable input = getIntent().getParcelableExtra(Intent.EXTRA_STREAM);
        Uri source = input instanceof Uri ? (Uri)input : null;
        if (!Intent.ACTION_SEND.equals(getIntent().getAction()) || source == null || !"content".equals(source.getScheme())
                || (getPackageName() + ".capture").equals(source.getAuthority()) || launch == null) {
            finish();
            return;
        }
        new Thread(() -> {
            try {
                MediaFiles.normalize(this, source, new File(getCacheDir(), "shared.jpg"));
                runOnUiThread(() -> {
                    startActivity(launch.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP));
                    UnityPlayer.UnitySendMessage("VirtualFitAI", "OnSharedPhoto", "");
                    finish();
                });
            } catch (Exception error) {
                runOnUiThread(() -> {
                    Toast.makeText(this, "Paylaşılan görsel açılamadı.", Toast.LENGTH_SHORT).show();
                    finish();
                });
            }
        }, "VirtualFit share").start();
    }
}
