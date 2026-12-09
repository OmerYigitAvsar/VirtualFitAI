package com.virtualfitai.media;

import android.app.Activity;
import android.content.ClipData;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.provider.MediaStore;
import android.view.Gravity;
import android.widget.TextView;
import com.unity3d.player.UnityPlayer;
import java.io.File;

public class PhotoActivity extends Activity {
    private static final int PICK = 410;
    private static final int CAPTURE = 411;
    private String target;

    public static void open(Activity parent, String target, boolean camera) {
        parent.runOnUiThread(() -> parent.startActivity(new Intent(parent, PhotoActivity.class)
                .putExtra("target", target).putExtra("camera", camera)));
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
        if (getIntent().getBooleanExtra("camera", false)) {
            try {
                File capture = CameraProvider.file(this);
                if (capture.exists() && !capture.delete()) throw new IllegalStateException();
                if (!capture.createNewFile()) throw new IllegalStateException();
                Uri uri = Uri.parse("content://" + getPackageName() + ".capture/photo.jpg");
                Intent intent = new Intent(MediaStore.ACTION_IMAGE_CAPTURE).putExtra(MediaStore.EXTRA_OUTPUT, uri);
                intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
                intent.setClipData(ClipData.newRawUri("VirtualFit AI", uri));
                startActivityForResult(intent, CAPTURE);
            } catch (Exception error) {
                complete("!Kamera açılamadı. Kamera uygulamasını ve erişim ayarlarını kontrol edin.");
            }
        } else {
            try {
                Intent picker = new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("image/*");
                picker.addCategory(Intent.CATEGORY_OPENABLE);
                startActivityForResult(picker, PICK);
            } catch (Exception error) {
                complete("!Android görsel seçicisi açılamadı.");
            }
        }
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != PICK && request != CAPTURE) return;
        File capture = CameraProvider.file(this);
        if (result != RESULT_OK) {
            if (request == CAPTURE) capture.delete();
            complete("!");
            return;
        }
        new Thread(() -> {
            String message;
            try {
                File ready = new File(getCacheDir(), "selected.jpg");
                if (request == CAPTURE) MediaFiles.normalize(capture, ready);
                else MediaFiles.normalize(this, data.getData(), ready);
                message = ready.getAbsolutePath();
            } catch (Exception error) {
                message = "!Fotoğraf okunamadı. Başka bir görsel seçin.";
            } finally {
                if (request == CAPTURE) capture.delete();
            }
            String value = message;
            runOnUiThread(() -> complete(value));
        }, "VirtualFit photo").start();
    }

    private void complete(String value) {
        UnityPlayer.UnitySendMessage(target, "OnNativePhoto", value);
        finish();
    }
}
