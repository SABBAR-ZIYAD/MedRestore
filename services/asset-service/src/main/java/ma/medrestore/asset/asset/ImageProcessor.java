package ma.medrestore.asset.asset;

import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.multipart.MultipartFile;

import javax.imageio.ImageIO;
import javax.imageio.ImageReader;
import javax.imageio.stream.ImageInputStream;
import java.awt.Graphics2D;
import java.awt.image.BufferedImage;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.util.Iterator;

@Component
public class ImageProcessor {
    private static final long MAX_IMAGE_BYTES = 10_000_000;
    private static final int MAX_SIDE = 4096;
    private static final long MAX_PIXELS = 16_000_000;

    public record CleanImage(byte[] bytes, String contentType, int width, int height) {}

    public CleanImage original(MultipartFile file) throws Exception {
        if (file.isEmpty()) throw error(HttpStatus.BAD_REQUEST, "Empty image");
        if (file.getSize() > MAX_IMAGE_BYTES) throw error(HttpStatus.PAYLOAD_TOO_LARGE, "Image too large");
        String mime = file.getContentType();
        if (!"image/png".equals(mime) && !"image/jpeg".equals(mime)) throw error(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Unsupported image");
        byte[] input = file.getBytes();
        try (ImageInputStream stream = ImageIO.createImageInputStream(new ByteArrayInputStream(input))) {
            Iterator<ImageReader> readers = ImageIO.getImageReaders(stream);
            if (!readers.hasNext()) throw error(HttpStatus.BAD_REQUEST, "Invalid image");
            ImageReader reader = readers.next();
            try {
                reader.setInput(stream);
                String format = reader.getFormatName();
                if (!("image/png".equals(mime) ? "png".equalsIgnoreCase(format) : "jpeg".equalsIgnoreCase(format)))
                    throw error(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Image format mismatch");
                int width = reader.getWidth(0), height = reader.getHeight(0);
                if (width > MAX_SIDE || height > MAX_SIDE || (long) width * height > MAX_PIXELS)
                    throw error(HttpStatus.PAYLOAD_TOO_LARGE, "Image dimensions too large");
                if (reader.getNumImages(true) != 1) throw error(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Multiple frames unsupported");
                BufferedImage decoded = reader.read(0);
                int components = decoded.getColorModel().getNumColorComponents();
                if (components != 1 && components != 3) throw error(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Unsupported image color");
                if ("image/jpeg".equals(mime) && decoded.getColorModel().hasAlpha())
                    throw error(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "JPEG alpha unsupported");
                int orientation = "image/jpeg".equals(mime) ? jpegOrientation(input) : 1;
                BufferedImage clean = transform(decoded, orientation, "image/png".equals(mime));
                try (ByteArrayOutputStream output = new ByteArrayOutputStream()) {
                    if (!ImageIO.write(clean, "image/png".equals(mime) ? "png" : "jpeg", output))
                        throw error(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Cannot encode image");
                    byte[] bytes = output.toByteArray();
                    if (bytes.length > MAX_IMAGE_BYTES) throw error(HttpStatus.PAYLOAD_TOO_LARGE, "Clean image too large");
                    return new CleanImage(bytes, mime, clean.getWidth(), clean.getHeight());
                }
            } finally {
                reader.dispose();
            }
        } catch (ResponseStatusException e) {
            throw e;
        } catch (Exception e) {
            throw error(HttpStatus.BAD_REQUEST, "Invalid image");
        }
    }

    public CleanImage result(MultipartFile file) throws Exception {
        if (file.isEmpty()) throw error(HttpStatus.BAD_REQUEST, "Empty result");
        if (file.getSize() > MAX_IMAGE_BYTES) throw error(HttpStatus.PAYLOAD_TOO_LARGE, "Result too large");
        if (!"image/png".equals(file.getContentType())) throw error(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Result must be PNG");
        byte[] input = file.getBytes();
        try (ImageInputStream stream = ImageIO.createImageInputStream(new ByteArrayInputStream(input))) {
            Iterator<ImageReader> readers = ImageIO.getImageReaders(stream);
            if (!readers.hasNext()) throw error(HttpStatus.BAD_REQUEST, "Invalid result");
            ImageReader reader = readers.next();
            try {
                reader.setInput(stream);
                if (!"png".equalsIgnoreCase(reader.getFormatName()) || reader.getNumImages(true) != 1)
                    throw error(HttpStatus.BAD_REQUEST, "Result must be a single PNG");
                int width = reader.getWidth(0), height = reader.getHeight(0);
                if (width > MAX_SIDE || height > MAX_SIDE || (long) width * height > MAX_PIXELS)
                    throw error(HttpStatus.PAYLOAD_TOO_LARGE, "Result dimensions too large");
                BufferedImage image = reader.read(0);
                if (image.getColorModel().getNumColorComponents() != 1 || image.getColorModel().hasAlpha())
                    throw error(HttpStatus.BAD_REQUEST, "Result must be grayscale");
                try (ByteArrayOutputStream output = new ByteArrayOutputStream()) {
                    if (!ImageIO.write(image, "png", output))
                        throw error(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Cannot encode result");
                    byte[] bytes = output.toByteArray();
                    if (bytes.length > MAX_IMAGE_BYTES) throw error(HttpStatus.PAYLOAD_TOO_LARGE, "Clean result too large");
                    return new CleanImage(bytes, "image/png", width, height);
                }
            } finally {
                reader.dispose();
            }
        } catch (ResponseStatusException e) {
            throw e;
        } catch (Exception e) {
            throw error(HttpStatus.BAD_REQUEST, "Invalid result");
        }
    }

    private BufferedImage transform(BufferedImage src, int orientation, boolean png) {
        int width = src.getWidth(), height = src.getHeight();
        boolean swap = orientation >= 5;
        BufferedImage out = new BufferedImage(swap ? height : width, swap ? width : height,
                png ? (src.getColorModel().hasAlpha() ? BufferedImage.TYPE_INT_ARGB : BufferedImage.TYPE_INT_RGB)
                        : BufferedImage.TYPE_INT_RGB);
        Graphics2D graphics = out.createGraphics();
        try {
            for (int y = 0; y < height; y++) for (int x = 0; x < width; x++) {
                int dx = switch (orientation) {
                    case 2, 3 -> width - 1 - x;
                    case 5, 8 -> y;
                    case 6, 7 -> height - 1 - y;
                    default -> x;
                };
                int dy = switch (orientation) {
                    case 3, 4 -> height - 1 - y;
                    case 5, 6 -> x;
                    case 7, 8 -> width - 1 - x;
                    default -> y;
                };
                out.setRGB(dx, dy, src.getRGB(x, y));
            }
        } finally {
            graphics.dispose();
        }
        return out;
    }

    private int jpegOrientation(byte[] bytes) {
        int p = 2;
        while (p + 4 < bytes.length && (bytes[p] & 255) == 255) {
            int marker = bytes[p + 1] & 255;
            if (marker == 0xDA || marker == 0xD9) break;
            int length = ((bytes[p + 2] & 255) << 8) | (bytes[p + 3] & 255);
            if (length < 2 || p + 2 + length > bytes.length) throw error(HttpStatus.BAD_REQUEST, "Invalid JPEG metadata");
            if (marker == 0xE1 && length >= 16 && bytes[p + 4] == 'E' && bytes[p + 5] == 'x'
                    && bytes[p + 6] == 'i' && bytes[p + 7] == 'f' && bytes[p + 8] == 0 && bytes[p + 9] == 0)
                return exifOrientation(bytes, p + 10, p + 2 + length);
            p += 2 + length;
        }
        return 1;
    }

    private int exifOrientation(byte[] data, int base, int end) {
        if (base + 8 > end) throw error(HttpStatus.BAD_REQUEST, "Invalid EXIF");
        boolean little = data[base] == 'I' && data[base + 1] == 'I';
        if (!little && !(data[base] == 'M' && data[base + 1] == 'M')) throw error(HttpStatus.BAD_REQUEST, "Invalid EXIF");
        if (word(data, base + 2, little) != 42) throw error(HttpStatus.BAD_REQUEST, "Invalid EXIF");
        long offset = dword(data, base + 4, little);
        long directory = base + offset;
        if (directory < base || directory + 2 > end) throw error(HttpStatus.BAD_REQUEST, "Invalid EXIF");
        int count = word(data, (int) directory, little);
        if (directory + 2L + count * 12L > end) throw error(HttpStatus.BAD_REQUEST, "Invalid EXIF");
        for (int i = 0; i < count; i++) {
            int entry = (int) directory + 2 + i * 12;
            if (word(data, entry, little) == 0x112) {
                if (word(data, entry + 2, little) != 3 || dword(data, entry + 4, little) != 1)
                    throw error(HttpStatus.BAD_REQUEST, "Invalid EXIF orientation");
                int value = word(data, entry + 8, little);
                if (value < 1 || value > 8) throw error(HttpStatus.BAD_REQUEST, "Invalid EXIF orientation");
                return value;
            }
        }
        return 1;
    }

    private int word(byte[] data, int p, boolean little) {
        return little ? (data[p] & 255) | ((data[p + 1] & 255) << 8)
                : ((data[p] & 255) << 8) | (data[p + 1] & 255);
    }

    private long dword(byte[] data, int p, boolean little) {
        return little ? (word(data, p, true) & 65535L) | ((long) word(data, p + 2, true) << 16)
                : ((long) word(data, p, false) << 16) | (word(data, p + 2, false) & 65535L);
    }

    private ResponseStatusException error(HttpStatus status, String message) {
        return new ResponseStatusException(status, message);
    }
}
