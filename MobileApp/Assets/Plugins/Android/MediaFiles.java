package com.virtualfitai.media;

import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.ImageDecoder;
import android.net.Uri;
import android.provider.MediaStore;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;

public final class MediaFiles {
    public static void normalizeFile(String source, String target) throws IOException {
        normalize(new File(source), new File(target));
    }

    static void normalize(File source, File target) throws IOException {
        normalize(ImageDecoder.createSource(source), target);
    }

    static Bitmap decode(File source) throws IOException {
        return decode(ImageDecoder.createSource(source));
    }

    static void normalize(Context context, Uri source, File target) throws IOException {
        normalize(ImageDecoder.createSource(context.getContentResolver(), source), target);
    }

    private static Bitmap decode(ImageDecoder.Source source) throws IOException {
        return ImageDecoder.decodeBitmap(source, (decoder, info, ignored) -> {
            int width = info.getSize().getWidth();
            int height = info.getSize().getHeight();
            double scale = Math.min(1., 1536. / Math.max(width, height));
            decoder.setTargetSize(Math.max(1, (int)(width * scale)), Math.max(1, (int)(height * scale)));
            decoder.setAllocator(ImageDecoder.ALLOCATOR_SOFTWARE);
        });
    }

    private static void normalize(ImageDecoder.Source source, File target) throws IOException {
        Bitmap bitmap = decode(source);
        if (bitmap.hasAlpha()) {
            Bitmap flattened = Bitmap.createBitmap(bitmap.getWidth(), bitmap.getHeight(), Bitmap.Config.ARGB_8888);
            Canvas canvas = new Canvas(flattened);
            canvas.drawColor(Color.WHITE);
            canvas.drawBitmap(bitmap, 0, 0, null);
            bitmap.recycle();
            bitmap = flattened;
        }
        File staged = File.createTempFile("normalized-", ".jpg", target.getParentFile());
        try {
            try (FileOutputStream stream = new FileOutputStream(staged)) {
                if (!bitmap.compress(Bitmap.CompressFormat.JPEG, 96, stream)) throw new IOException("JPEG encoding failed");
            }
            if (!staged.renameTo(target)) throw new IOException("Could not store image");
        } finally {
            bitmap.recycle();
            staged.delete();
        }
    }

    public static boolean save(Context context, String path, String name) {
        ContentResolver resolver = context.getContentResolver();
        ContentValues item = new ContentValues();
        item.put(MediaStore.Images.Media.DISPLAY_NAME, name);
        item.put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg");
        item.put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/VirtualFit AI");
        item.put(MediaStore.Images.Media.IS_PENDING, 1);
        Uri entry = null;
        try {
            entry = resolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, item);
            if (entry == null) return false;
            try (FileInputStream in = new FileInputStream(path); OutputStream out = resolver.openOutputStream(entry)) {
                if (out == null) throw new IOException("Could not open gallery output");
                byte[] buffer = new byte[8192];
                int count;
                while ((count = in.read(buffer)) != -1) out.write(buffer, 0, count);
            }
            ContentValues complete = new ContentValues();
            complete.put(MediaStore.Images.Media.IS_PENDING, 0);
            if (resolver.update(entry, complete, null, null) != 1) throw new IOException("Could not publish image");
            return true;
        } catch (Exception error) {
            if (entry != null) resolver.delete(entry, null, null);
            return false;
        }
    }
}
