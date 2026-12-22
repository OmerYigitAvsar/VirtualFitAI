package com.virtualfitai.media;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.TextView;
import com.unity3d.player.UnityPlayer;
import java.io.File;

public class PhotoActivity extends Activity {
    private static final int PICK = 410;
    private String target;

    public static void open(Activity parent, String target, boolean validatePerson) {
        parent.runOnUiThread(() -> parent.startActivity(new Intent(parent, PhotoActivity.class)
                .putExtra("target", target).putExtra("validatePerson", validatePerson)));
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        target = getIntent().getStringExtra("target");
        TextView label = new TextView(this);
        label.setText("Fotoğraf hazırlanıyor…");
        label.setTextSize(18);
        label.setTextColor(Color.rgb(35, 27, 44));
        label.setBackgroundColor(Color.rgb(250, 246, 240));
        label.setGravity(Gravity.CENTER);
        setContentView(label);
        if (state != null) return;
        try {
            Intent picker = new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("image/*");
            picker.addCategory(Intent.CATEGORY_OPENABLE);
            startActivityForResult(picker, PICK);
        } catch (Exception error) {
            complete("!Android görsel seçicisi açılamadı.");
        }
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != PICK) return;
        if (result != RESULT_OK || data == null || data.getData() == null) {
            complete("!");
            return;
        }
        new Thread(() -> {
            String message;
            File ready = null;
            try {
                ready = File.createTempFile("selected-", ".jpg", getCacheDir());
                MediaFiles.normalize(this, data.getData(), ready);
                String issue = getIntent().getBooleanExtra("validatePerson", false) ? PoseCheck.still(this, ready, false) : null;
                message = issue == null ? ready.getAbsolutePath() : "!" + issue;
            } catch (Exception error) {
                message = "!Fotoğraf okunamadı veya poz doğrulanamadı. Başka bir görsel seçin.";
            }
            if (ready != null && message.startsWith("!")) ready.delete();
            String value = message;
            runOnUiThread(() -> complete(value));
        }, "VirtualFit photo").start();
    }

    private void complete(String value) {
        if (target != null) UnityPlayer.UnitySendMessage(target, "OnNativePhoto", value);
        finish();
    }
}
