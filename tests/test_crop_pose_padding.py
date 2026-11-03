import unittest
try:
    from PIL import Image
except ImportError:
    Image = None

from scripts.crop_pose_padding import crop_side_padding


@unittest.skipUnless(Image is not None, 'Pillow is in the existing image-processing environment')
class CropPaddingTests(unittest.TestCase):
    def test_padding_removal_preserves_all_retained_pixels(self):
        image = Image.new('RGB', (8, 4))
        for x in range(2, 6):
            for y in range(4):
                image.putpixel((x, y), (x * 30, y * 40, 200))
        cropped, maximum = crop_side_padding(image, (2, 0, 6, 4))
        self.assertEqual(cropped.size, (4, 4))
        self.assertEqual(maximum, 0)
        self.assertEqual(list(cropped.getdata()), [image.getpixel((x, y)) for y in range(4) for x in range(2, 6)])
        self.assertEqual(image.size, (8, 4))


    def test_refuses_nonpadding_removal_and_vertical_crop(self):
        image = Image.new('RGB', (8, 4))
        image.putpixel((0, 0), (0, 17, 0))
        with self.assertRaisesRegex(ValueError, 'dark-padding'):
            crop_side_padding(image, (2, 0, 6, 4))
        with self.assertRaisesRegex(ValueError, 'full-height'):
            crop_side_padding(image, (2, 1, 6, 4))
