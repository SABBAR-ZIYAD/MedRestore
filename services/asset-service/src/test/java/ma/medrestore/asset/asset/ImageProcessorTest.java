package ma.medrestore.asset.asset;

import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.web.server.ResponseStatusException;

import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;

import static org.junit.jupiter.api.Assertions.*;

class ImageProcessorTest {
    private final ImageProcessor processor = new ImageProcessor();

    @Test
    void rejectsSpoofedFormat() throws Exception {
        var file = new MockMultipartFile("file", "fake.png", "image/png", image("jpeg", 2, 2, BufferedImage.TYPE_INT_RGB));
        ResponseStatusException error = assertThrows(ResponseStatusException.class, () -> processor.original(file));
        assertEquals(HttpStatus.UNSUPPORTED_MEDIA_TYPE, error.getStatusCode());
    }

    @Test
    void rotatesJpegAndRemovesExif() throws Exception {
        byte[] jpeg = image("jpeg", 2, 1, BufferedImage.TYPE_INT_RGB);
        byte[] exif = { 'E','x','i','f',0,0, 'I','I',42,0, 8,0,0,0, 1,0,
                0x12,1, 3,0, 1,0,0,0, 6,0,0,0, 0,0,0,0 };
        ByteArrayOutputStream tagged = new ByteArrayOutputStream();
        tagged.write(jpeg, 0, 2);
        tagged.write(new byte[]{(byte) 0xff, (byte) 0xe1, 0, (byte) (exif.length + 2)});
        tagged.write(exif);
        tagged.write(jpeg, 2, jpeg.length - 2);
        var file = new MockMultipartFile("file", "rotated.jpg", "image/jpeg", tagged.toByteArray());
        var clean = processor.original(file);
        assertEquals(1, clean.width());
        assertEquals(2, clean.height());
        assertEquals(0xff, clean.bytes()[0] & 255);
        assertEquals(0xd8, clean.bytes()[1] & 255);
        assertFalse(new String(clean.bytes(), java.nio.charset.StandardCharsets.ISO_8859_1).contains("Exif"));
    }

    @Test
    void acceptsGrayscaleResultsAtDifferentDimensions() throws Exception {
        for (int[] dimensions : new int[][] {{64, 64}, {224, 224}, {320, 192}, {512, 512}}) {
            var file = new MockMultipartFile("file", "result.png", "image/png",
                    image("png", dimensions[0], dimensions[1], BufferedImage.TYPE_BYTE_GRAY));
            var result = processor.result(file);
            assertEquals(dimensions[0], result.width());
            assertEquals(dimensions[1], result.height());
            assertEquals("image/png", result.contentType());
        }
    }

    @Test
    void rejectsInvalidResultColorAndDimensions() throws Exception {
        var rgb = new MockMultipartFile("file", "result.png", "image/png", image("png", 64, 64, BufferedImage.TYPE_INT_RGB));
        assertEquals(HttpStatus.BAD_REQUEST, assertThrows(ResponseStatusException.class,
                () -> processor.result(rgb)).getStatusCode());
        var tooWide = new MockMultipartFile("file", "result.png", "image/png",
                image("png", 4097, 1, BufferedImage.TYPE_BYTE_GRAY));
        assertEquals(HttpStatus.PAYLOAD_TOO_LARGE, assertThrows(ResponseStatusException.class,
                () -> processor.result(tooWide)).getStatusCode());
    }

    private byte[] image(String format, int width, int height, int type) throws Exception {
        BufferedImage image = new BufferedImage(width, height, type);
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        ImageIO.write(image, format, bytes);
        return bytes.toByteArray();
    }
}
