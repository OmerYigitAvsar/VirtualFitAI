package com.virtualfitai.media;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Rect;
import android.os.Bundle;
import android.os.Build;
import android.os.SystemClock;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import androidx.activity.ComponentActivity;
import androidx.camera.core.CameraSelector;
import androidx.camera.core.ImageAnalysis;
import androidx.camera.core.ImageCapture;
import androidx.camera.core.ImageCaptureException;
import androidx.camera.core.ImageProxy;
import androidx.camera.core.Preview;
import androidx.camera.core.UseCaseGroup;
import androidx.camera.core.ViewPort;
import androidx.camera.lifecycle.ProcessCameraProvider;
import androidx.camera.view.PreviewView;
import androidx.core.content.ContextCompat;
import com.unity3d.player.UnityPlayer;
import java.io.File;
import java.io.IOException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class SmartCameraActivity extends ComponentActivity {
    private static final int CAMERA_PERMISSION = 418;
    private static final int INK = Color.rgb(37, 27, 46), PAPER = Color.rgb(250, 246, 240);
    private static final int RED = Color.rgb(205, 63, 76), GREEN = Color.rgb(37, 171, 119);
    private static final int[] MOTION_POINTS = {0,11,12,15,16,23,24,27,28};
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final Runnable clock = this::tick;
    private PreviewView preview;
    private Guide guide;
    private TextView instruction, counter;
    private Button shutter, flip;
    private ProcessCameraProvider provider;
    private ImageCapture capture;
    private volatile PoseCheck check;
    private String recipient;
    private volatile int cameraGeneration;
    private volatile long lastAnalysis;
    private long lastFrame, validSince;
    private boolean front, taking, completed;
    private float[][] previous;

    public static void open(Activity parent, String receiver) {
        parent.runOnUiThread(() -> parent.startActivity(new Intent(parent, SmartCameraActivity.class).putExtra("target", receiver)));
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        recipient = getIntent().getStringExtra("target");
        makeScreen();
        getOnBackPressedDispatcher().addCallback(this, new androidx.activity.OnBackPressedCallback(true) {
            @Override public void handleOnBackPressed() { finishWith("!"); }
        });
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) loadCamera();
        else requestPermissions(new String[]{Manifest.permission.CAMERA}, CAMERA_PERMISSION);
    }

    @Override public void onRequestPermissionsResult(int code, String[] permissions, int[] result) {
        super.onRequestPermissionsResult(code, permissions, result);
        if (code != CAMERA_PERMISSION) return;
        if (result.length > 0 && result[0] == PackageManager.PERMISSION_GRANTED) loadCamera();
        else finishWith("!Akıllı çekim için kamera izni gerekir. Galeriden de boydan bir fotoğraf seçebilirsin.");
    }

    private int dp(int value) { return Math.round(value * getResources().getDisplayMetrics().density); }

    private void makeScreen() {
        LinearLayout screen = new LinearLayout(this);
        screen.setOrientation(LinearLayout.VERTICAL);
        screen.setBackgroundColor(PAPER);
        screen.setOnApplyWindowInsetsListener((view, insets) -> {
            android.graphics.Insets bars = Build.VERSION.SDK_INT >= 30
                    ? insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout())
                    : insets.getSystemWindowInsets();
            view.setPadding(dp(14) + bars.left, dp(10) + bars.top, dp(14) + bars.right, dp(10) + bars.bottom);
            return insets;
        });
        TextView title = label("Akıllı kamera", 24);
        title.setTypeface(null, android.graphics.Typeface.BOLD);
        screen.addView(title);
        instruction = label("Kamera hazırlanıyor…", 17);
        instruction.setMinLines(2);
        screen.addView(instruction);

        FrameLayout stage = new FrameLayout(this);
        stage.setBackgroundColor(Color.BLACK);
        preview = new PreviewView(this);
        preview.setImplementationMode(PreviewView.ImplementationMode.COMPATIBLE);
        preview.setScaleType(PreviewView.ScaleType.FILL_CENTER);
        stage.addView(preview, new FrameLayout.LayoutParams(-1, -1));
        guide = new Guide();
        stage.addView(guide, new FrameLayout.LayoutParams(-1, -1));
        counter = label("", 62);
        counter.setTextColor(Color.WHITE);
        counter.setShadowLayer(dp(6), 0, 0, Color.BLACK);
        FrameLayout.LayoutParams center = new FrameLayout.LayoutParams(-2, -2, Gravity.CENTER);
        stage.addView(counter, center);
        screen.addView(stage, new LinearLayout.LayoutParams(-1, 0, 1));

        TextView hint = label("Telefonu sabit bir yüzeye yerleştirin veya birinden yardım isteyin. Aynadan çekim önerilmez.", 13);
        hint.setPadding(0, dp(6), 0, dp(4));
        screen.addView(hint);
        shutter = new Button(this);
        shutter.setText("Fotoğraf çek");
        shutter.setAllCaps(false);
        shutter.setEnabled(false);
        shutter.setOnClickListener(view -> takePhoto());
        screen.addView(shutter, new LinearLayout.LayoutParams(-1, dp(48)));
        LinearLayout controls = new LinearLayout(this);
        Button close = new Button(this);
        close.setText("Vazgeç"); close.setAllCaps(false);
        close.setOnClickListener(view -> finishWith("!"));
        flip = new Button(this);
        flip.setText("Kamerayı değiştir"); flip.setAllCaps(false); flip.setEnabled(false);
        flip.setOnClickListener(view -> { front = !front; bindCamera(); });
        controls.addView(close, new LinearLayout.LayoutParams(0, dp(48), 1));
        controls.addView(flip, new LinearLayout.LayoutParams(0, dp(48), 1));
        screen.addView(controls);
        setContentView(screen);
    }

    private TextView label(String text, int sp) {
        TextView label = new TextView(this);
        label.setText(text); label.setTextSize(sp); label.setTextColor(INK);
        return label;
    }

    private void loadCamera() {
        var future = ProcessCameraProvider.getInstance(this);
        future.addListener(() -> {
            if (isFinishing() || isDestroyed()) return;
            try {
                provider = future.get();
                if (!provider.hasCamera(CameraSelector.DEFAULT_BACK_CAMERA)) front = true;
                preview.post(this::bindCamera);
            } catch (Exception error) { finishWith("!Kamera başlatılamadı. Galeriden fotoğraf seçebilirsin."); }
        }, ContextCompat.getMainExecutor(this));
    }

    private void bindCamera() {
        if (provider == null || isFinishing() || isDestroyed()) return;
        ViewPort viewport = preview.getViewPort();
        if (viewport == null) { preview.postDelayed(this::bindCamera, 100); return; }
        int generation = ++cameraGeneration;
        resetFrame("Kamera hazırlanıyor…");
        previous = null;
        try {
            provider.unbindAll();
            int rotation = preview.getDisplay().getRotation();
            Preview stream = new Preview.Builder().setTargetRotation(rotation).build();
            stream.setSurfaceProvider(preview.getSurfaceProvider());
            ImageAnalysis analysis = new ImageAnalysis.Builder().setTargetRotation(rotation)
                    .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST).build();
            analysis.setAnalyzer(worker, frame -> analyze(frame, generation));
            capture = new ImageCapture.Builder().setTargetRotation(rotation)
                    .setCaptureMode(ImageCapture.CAPTURE_MODE_MAXIMIZE_QUALITY).setJpegQuality(97).build();
            provider.bindToLifecycle(this, front ? CameraSelector.DEFAULT_FRONT_CAMERA : CameraSelector.DEFAULT_BACK_CAMERA,
                    new UseCaseGroup.Builder().setViewPort(viewport).addUseCase(stream).addUseCase(analysis).addUseCase(capture).build());
            flip.setEnabled(provider.hasCamera(CameraSelector.DEFAULT_FRONT_CAMERA) && provider.hasCamera(CameraSelector.DEFAULT_BACK_CAMERA));
            preview.removeCallbacks(clock);
            preview.post(clock);
        } catch (Exception error) { finishWith("!Bu cihazda kamera önizlemesi açılamadı."); }
    }

    private void analyze(ImageProxy frame, int generation) {
        Bitmap bitmap = null;
        long now = SystemClock.uptimeMillis();
        try {
            if (cameraGeneration != generation || now - lastAnalysis < 132) return;
            lastAnalysis = now;
            if (check == null) check = new PoseCheck(this, true);
            bitmap = frame.toBitmap();
            Rect crop = frame.getCropRect();
            if (bitmap.getWidth() == frame.getWidth() && bitmap.getHeight() == frame.getHeight())
                bitmap = replace(bitmap, Bitmap.createBitmap(bitmap, crop.left, crop.top, crop.width(), crop.height()));
            int rotation = frame.getImageInfo().getRotationDegrees();
            if (rotation != 0) {
                Matrix transform = new Matrix(); transform.postRotate(rotation);
                bitmap = replace(bitmap, Bitmap.createBitmap(bitmap, 0, 0, bitmap.getWidth(), bitmap.getHeight(), transform, true));
            }
            float scale = Math.min(1f, 640f / Math.max(bitmap.getWidth(), bitmap.getHeight()));
            if (scale < 1f) bitmap = replace(bitmap, Bitmap.createScaledBitmap(bitmap,
                    Math.round(bitmap.getWidth() * scale), Math.round(bitmap.getHeight() * scale), true));
            PoseCheck.Verdict verdict = check.check(bitmap, now, true);
            runOnUiThread(() -> receive(generation, now, verdict));
        } catch (Exception error) {
            runOnUiThread(() -> { if (generation == cameraGeneration) resetFrame("Poz doğrulanamadı. Telefonu sabit tutun."); });
        } finally {
            if (bitmap != null) bitmap.recycle();
            frame.close();
        }
    }

    private static Bitmap replace(Bitmap previous, Bitmap next) { if (previous != next) previous.recycle(); return next; }

    private void receive(int generation, long time, PoseCheck.Verdict verdict) {
        if (isFinishing() || generation != cameraGeneration || taking) return;
        lastFrame = time;
        boolean moved = false;
        if (verdict.valid() && previous != null) for (int i : MOTION_POINTS) {
            if (Math.hypot(previous[i][0] - verdict.points[i][0], previous[i][1] - verdict.points[i][1]) > check.rule("max_motion")) {
                moved = true; break;
            }
        }
        previous = verdict.valid() ? verdict.points : null;
        if (moved || !verdict.valid()) resetFrame(moved ? "Sabit durun. Geri sayım yeniden başlayacak." : verdict.issue);
        else {
            if (validSince == 0) validSince = time;
            guide.valid = true;
            guide.invalidate();
            instruction.setText(PoseCheck.READY);
        }
    }

    private void tick() {
        if (isDestroyed() || isFinishing()) return;
        if (!taking && check != null && validSince != 0) {
            long now = SystemClock.uptimeMillis();
            double elapsed = now - validSince, stable = check.rule("stable_ms");
            if (now - lastFrame > check.rule("frame_expiry_ms")) resetFrame("Görüntü bekleniyor. Telefonu sabit tutun.");
            else if (elapsed >= stable) {
                shutter.setEnabled(true);
                double remaining = check.rule("countdown_ms") - (elapsed - stable);
                if (remaining <= 0) takePhoto();
                else counter.setText(Integer.toString((int) Math.ceil(remaining / 1000)));
            }
        }
        preview.postDelayed(clock, 80);
    }

    private void resetFrame(String message) {
        validSince = 0;
        shutter.setEnabled(false);
        counter.setText("");
        guide.valid = false;
        guide.invalidate();
        instruction.setText(message);
    }

    private void takePhoto() {
        long now = SystemClock.uptimeMillis();
        if (taking || capture == null || check == null || validSince == 0 ||
                now - validSince < check.rule("stable_ms") || now - lastFrame > check.rule("frame_expiry_ms")) return;
        taking = true;
        flip.setEnabled(false);
        shutter.setEnabled(false);
        counter.setText("");
        instruction.setText("Çekilen fotoğraf doğrulanıyor…");
        final File raw;
        try { raw = File.createTempFile("camera-", ".jpg", getCacheDir()); }
        catch (IOException error) { retry("Fotoğraf yazılamadı. Yeniden deneyin."); return; }
        capture.takePicture(new ImageCapture.OutputFileOptions.Builder(raw).build(), worker, new ImageCapture.OnImageSavedCallback() {
            @Override public void onImageSaved(ImageCapture.OutputFileResults output) {
                File ready = null;
                try {
                    ready = File.createTempFile("verified-", ".jpg", getCacheDir());
                    MediaFiles.normalize(raw, ready);
                    String issue = PoseCheck.still(SmartCameraActivity.this, ready, true);
                    if (issue != null) {
                        ready.delete();
                        runOnUiThread(() -> retry(issue));
                    } else {
                        File accepted = ready;
                        runOnUiThread(() -> {
                            if (completed || isDestroyed() || isFinishing()) accepted.delete();
                            else finishWith(accepted.getAbsolutePath());
                        });
                    }
                } catch (Exception error) {
                    if (ready != null) ready.delete();
                    runOnUiThread(() -> retry("Çekilen fotoğraf doğrulanamadı. Yeniden deneyin."));
                } finally { raw.delete(); }
            }

            @Override public void onError(ImageCaptureException error) {
                raw.delete();
                runOnUiThread(() -> retry("Fotoğraf çekilemedi. Yeniden deneyin."));
            }
        });
    }

    private void retry(String issue) {
        if (isFinishing() || isDestroyed()) return;
        taking = false;
        previous = null;
        resetFrame(issue);
        preview.postDelayed(() -> { if (!isFinishing() && provider != null) try {
            flip.setEnabled(provider.hasCamera(CameraSelector.DEFAULT_FRONT_CAMERA) && provider.hasCamera(CameraSelector.DEFAULT_BACK_CAMERA));
        } catch (Exception ignored) { flip.setEnabled(false); } }, 500);
    }

    private void finishWith(String path) {
        if (completed) return;
        completed = true;
        if (recipient != null) UnityPlayer.UnitySendMessage(recipient, "OnNativePhoto", path);
        finish();
    }

    @Override public void onPause() {
        super.onPause();
        if (preview != null) resetFrame("Kamera bekleniyor…");
        previous = null;
    }

    @Override public void onDestroy() {
        ++cameraGeneration;
        preview.removeCallbacks(clock);
        if (provider != null) provider.unbindAll();
        worker.execute(() -> { if (check != null) check.close(); });
        worker.shutdown();
        super.onDestroy();
    }

    private final class Guide extends View {
        final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        boolean valid;
        Guide() { super(SmartCameraActivity.this); setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO); }
        @Override protected void onDraw(Canvas c) {
            float w = getWidth(), h = getHeight();
            int tone = valid ? GREEN : RED;
            paint.setColor(tone); paint.setAlpha(178); paint.setStyle(Paint.Style.STROKE); paint.setStrokeWidth(dp(2));
            c.drawRoundRect(w * .07f, h * .05f, w * .93f, h * .95f, dp(18), dp(18), paint);
            paint.setStyle(Paint.Style.FILL); paint.setAlpha(54);
            c.drawOval(w * .425f, h * .09f, w * .575f, h * .245f, paint);
            Path torso = new Path();
            torso.moveTo(w * .365f, h * .28f); torso.lineTo(w * .635f, h * .28f);
            torso.lineTo(w * .58f, h * .57f); torso.lineTo(w * .42f, h * .57f); torso.close();
            c.drawPath(torso, paint);
            paint.setStrokeCap(Paint.Cap.ROUND);
            paint.setStrokeWidth(w * .060f);
            c.drawLine(w * .38f, h * .30f, w * .31f, h * .59f, paint);
            c.drawLine(w * .62f, h * .30f, w * .69f, h * .59f, paint);
            paint.setStrokeWidth(w * .085f);
            c.drawLine(w * .455f, h * .55f, w * .39f, h * .90f, paint);
            c.drawLine(w * .545f, h * .55f, w * .61f, h * .90f, paint);
        }
    }
}
