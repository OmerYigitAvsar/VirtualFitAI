package com.virtualfitai.media;

import android.content.Context;
import android.graphics.Bitmap;
import com.google.mediapipe.framework.image.BitmapImageBuilder;
import com.google.mediapipe.framework.image.MPImage;
import com.google.mediapipe.tasks.components.containers.Landmark;
import com.google.mediapipe.tasks.components.containers.NormalizedLandmark;
import com.google.mediapipe.tasks.core.BaseOptions;
import com.google.mediapipe.tasks.vision.core.RunningMode;
import com.google.mediapipe.tasks.vision.poselandmarker.PoseLandmarker;
import com.google.mediapipe.tasks.vision.poselandmarker.PoseLandmarkerResult;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.InputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.List;
import org.json.JSONObject;

final class PoseCheck implements AutoCloseable {
    static final String READY = "Pozisyonunuz uygun. Sabit durun.";
    private static final int[] BODY = {0,2,5,7,8,11,12,13,14,15,16,23,24,25,26,27,28,29,30,31,32};
    private static final int[] FEET = {27,28,29,30,31,32};
    private static final int[] HEAD = {0,2,5,7,8};
    private static final int[] HANDS = {13,15,19,14,16,20};
    private static volatile ByteBuffer model;
    final JSONObject rules;
    private final PoseLandmarker landmarker;
    private final boolean live;

    static final class Verdict {
        final String issue;
        final float[][] points;
        Verdict(String issue, float[][] points) { this.issue = issue; this.points = points; }
        boolean valid() { return issue == null; }
    }

    PoseCheck(Context context, boolean live) throws Exception {
        this.live = live;
        rules = new JSONObject(new String(asset(context, "pose_rules.json"), StandardCharsets.UTF_8));
        BaseOptions base = BaseOptions.builder().setModelAssetBuffer(modelBuffer(context)).build();
        landmarker = PoseLandmarker.createFromOptions(context, PoseLandmarker.PoseLandmarkerOptions.builder()
                .setBaseOptions(base).setRunningMode(live ? RunningMode.VIDEO : RunningMode.IMAGE)
                .setNumPoses(2).setMinPoseDetectionConfidence(.5f).setMinPosePresenceConfidence(.5f)
                .setMinTrackingConfidence(.5f).build());
    }

    private static synchronized ByteBuffer modelBuffer(Context context) throws IOException {
        if (model == null) {
            byte[] bytes = asset(context, "pose_landmarker_lite.task");
            model = ByteBuffer.allocateDirect(bytes.length);
            model.put(bytes).rewind();
        }
        return model.duplicate();
    }

    private static byte[] asset(Context context, String path) throws IOException {
        try (InputStream input = context.getAssets().open(path); ByteArrayOutputStream buffer = new ByteArrayOutputStream()) {
            byte[] chunk = new byte[8192];
            int count;
            while ((count = input.read(chunk)) != -1) buffer.write(chunk, 0, count);
            return buffer.toByteArray();
        }
    }

    static String still(Context context, File file, boolean fromCamera) throws Exception {
        Bitmap bitmap = MediaFiles.decode(file);
        try (PoseCheck check = new PoseCheck(context, false)) {
            if (Math.min(bitmap.getWidth(), bitmap.getHeight()) < check.rules.getInt("min_photo_edge"))
                return "Daha yüksek çözünürlüklü, boydan bir fotoğraf seçin.";
            return check.check(bitmap, 0, fromCamera).issue;
        } finally { bitmap.recycle(); }
    }

    Verdict check(Bitmap bitmap, long milliseconds, boolean frameGuide) {
        MPImage input = new BitmapImageBuilder(bitmap).build();
        try {
            PoseLandmarkerResult result = live ? landmarker.detectForVideo(input, milliseconds) : landmarker.detect(input);
            if (result.landmarks().isEmpty()) {
                double[] stats = imageStats(bitmap, .2f, .15f, .8f, .85f);
                return new Verdict(stats[0] < rule("min_light") ? "Daha aydınlık bir ortama geçin." :
                        "Kameraya dönüp boydan kadraja girin.", null);
            }
            if (result.landmarks().size() != 1) return new Verdict("Kadrajda yalnızca bir kişi bulunmalıdır.", null);
            List<NormalizedLandmark> marks = result.landmarks().get(0);
            List<Landmark> world = result.worldLandmarks().get(0);
            float[][] p = new float[marks.size()][3];
            for (int i = 0; i < p.length; i++) {
                NormalizedLandmark point = marks.get(i);
                p[i][0] = point.x(); p[i][1] = point.y();
                p[i][2] = Math.min(point.visibility().orElse(0f), point.presence().orElse(0f));
                if (!Float.isFinite(p[i][0]) || !Float.isFinite(p[i][1]))
                    return new Verdict("Vücut noktaları algılanamadı.", null);
            }
            return new Verdict(issue(bitmap, p, world, frameGuide), p);
        } finally { input.close(); }
    }

    private String issue(Bitmap bitmap, float[][] p, List<Landmark> world, boolean frameGuide) {
        float left = 1, right = 0, bottom = 0, head = 1;
        for (int i : HEAD) head = Math.min(head, p[i][1]);
        for (int i : BODY) {
            left = Math.min(left, p[i][0]); right = Math.max(right, p[i][0]); bottom = Math.max(bottom, p[i][1]);
        }
        float sy = (p[11][1] + p[12][1]) * .5f;
        float top = head - Math.max(0, sy - head) * .38f;
        double margin = rule("frame_margin");
        if (!visible(p, 0) || top < margin) return "Başınız kadraj dışında.";
        for (int i : FEET) if (!visible(p, i)) return "Ayaklarınız görünmüyor.";
        if (bottom > 1 - margin) return "Ayaklarınız görünmüyor.";
        for (int i : BODY) if (!visible(p, i)) return "Omuz, kollar, kalça ve dizler de görünmelidir.";
        if (left < margin || right > 1 - margin) return "Kollarınız kadraj içinde kalmalı.";
        if (bottom - top < rule(frameGuide ? "live_min_height" : "photo_min_height")) return "Biraz daha yaklaşın.";
        if (frameGuide && bottom - top > rule("live_max_height")) return "Biraz geri gidin.";
        float sx = (p[11][0] + p[12][0]) * .5f, hx = (p[23][0] + p[24][0]) * .5f;
        float hy = (p[23][1] + p[24][1]) * .5f, torso = Math.max(.01f, hy - sy);
        float width = Math.abs(p[11][0] - p[12][0]);
        if (Math.max(Math.abs(sx - .5f), Math.abs(hx - .5f)) > rule("max_center_offset"))
            return "Vücudunuzu çerçeveye ortalayın.";
        float aspect = (float) bitmap.getWidth() / bitmap.getHeight();
        double yaw = Math.abs(world.get(11).z() - world.get(12).z()) / Math.max(.02f, Math.abs(world.get(11).x() - world.get(12).x()));
        if (width * aspect / torso < rule("min_shoulder_ratio") || yaw > rule("max_shoulder_yaw") || Math.abs(p[0][0] - sx) > width * .48f)
            return "Kameraya doğru dönün.";
        if (Math.abs(hx - sx) * aspect / torso > rule("max_lean") || Math.abs(p[11][1] - p[12][1]) / torso > .25f ||
                (p[27][1] + p[28][1]) / 2 - hy < torso * 1.12f) return "Dik durun ve iki ayağınızı yere basın.";
        for (int i : HANDS) if (p[i][1] > sy - torso * .12f && p[i][1] < hy + torso * .25f && Math.abs(p[i][0] - (sx + hx) / 2) < width * .49f)
            return "Ellerinizi gövdenizden uzaklaştırın.";
        if (Math.abs(p[15][0] - hx) < width * .55f || Math.abs(p[16][0] - hx) < width * .55f)
            return "Kollarınızı hafifçe iki yana açın.";
        double[] stats = imageStats(bitmap, left, top, right, bottom);
        if (stats[0] < rule("min_light") || stats[1] > .75) return "Daha aydınlık bir ortama geçin.";
        if (stats[0] > rule("max_light")) return "Doğrudan ışığı azaltın. Görüntü aşırı parlak.";
        if (stats[2] < rule("min_sharpness")) return "Görüntü bulanık. Telefonu sabit tutun.";
        return null;
    }

    private boolean visible(float[][] p, int index) { return p[index][2] >= rule("visibility"); }
    double rule(String key) { return rules.optDouble(key); }

    private static double[] imageStats(Bitmap image, float left, float top, float right, float bottom) {
        final int width = 144, height = 216;
        int x = Math.max(0, (int) (left * image.getWidth())), y = Math.max(0, (int) (top * image.getHeight()));
        int w = Math.min(image.getWidth() - x, Math.max(1, (int) ((right - left) * image.getWidth())));
        int h = Math.min(image.getHeight() - y, Math.max(1, (int) ((bottom - top) * image.getHeight())));
        Bitmap crop = Bitmap.createBitmap(image, x, y, w, h);
        Bitmap sample = Bitmap.createScaledBitmap(crop, width, height, true);
        int[] pixels = new int[width * height];
        sample.getPixels(pixels, 0, width, 0, 0, width, height);
        if (sample != crop) sample.recycle();
        if (crop != image) crop.recycle();
        long sum = 0, dark = 0;
        for (int i = 0; i < pixels.length; i++) {
            int rgb = pixels[i];
            int luma = (77 * ((rgb >> 16) & 255) + 150 * ((rgb >> 8) & 255) + 29 * (rgb & 255)) >> 8;
            sum += luma; if (luma < 32) dark++;
            pixels[i] = luma;
        }
        double lsum = 0, power = 0;
        for (int row = 1; row < height - 1; row++) for (int col = 1; col < width - 1; col++) {
            int i = row * width + col;
            int value = pixels[i - 1] + pixels[i + 1] + pixels[i - width] + pixels[i + width] - 4 * pixels[i];
            lsum += value; power += value * value;
        }
        int count = (width - 2) * (height - 2);
        return new double[]{(double) sum / pixels.length, (double) dark / pixels.length,
                power / count - Math.pow(lsum / count, 2)};
    }

    @Override public void close() { landmarker.close(); }
}
