"""Lossless full-height side-padding removal; no pose inference or resizing."""


def crop_side_padding(image, box, maximum_padding_value=16):
    if image.mode != 'RGB':
        raise ValueError('RGB image required')
    width, height = image.size
    if len(box) != 4 or any(type(v) is not int for v in box):
        raise ValueError('Four integer crop coordinates required')
    left, top, right, bottom = box
    if not (0 < left < right < width and top == 0 and bottom == height):
        raise ValueError('Only full-height side-padding removal allowed')
    strips = (image.crop((0, 0, left, height)), image.crop((right, 0, width, height)))
    removed_maximum = max(high for strip in strips for low, high in strip.getextrema())
    if removed_maximum > maximum_padding_value:
        raise ValueError('Removed pixels exceed the dark-padding limit')
    return image.crop(box), removed_maximum
