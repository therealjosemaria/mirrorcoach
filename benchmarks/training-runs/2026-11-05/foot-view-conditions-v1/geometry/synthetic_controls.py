"""Six fixed known-camera/known-plane fixtures, not estimated real calibration."""
from copy import deepcopy
import math

from rectified_yaw import inverse, transform, recover_yaw, CONDITIONS


def scene(camera_degrees, paired_yaw_degrees):
    angle = math.radians(camera_degrees)
    c, s = math.cos(angle), math.sin(angle)
    f, cx, cy = 600., 640., 240.
    plane_to_image = [[f*c+cx*s, f*s-cx*c, 3*cx],
                      [cy*s, -cy*c, f+3*cy], [s, -c, 3.]]
    mapping = {'camera_id': 'synthetic_' + str(camera_degrees), 'image_size': [1280, 960],
               'crop_xywh': [0, 0, 1280, 960], 'resize_wh': [1280, 960],
               'pixel_aspect_ratio': 1., 'mirrored': False, 'rotation_degrees': 0.,
               'lens_treatment': 'exact_synthetic_undistorted'}
    context = {'context_id': 'known_' + str(camera_degrees), 'image_mapping': mapping,
               'image_to_metric_plane': inverse(plane_to_image), 'metric_unit': 'm',
               'body_forward': (0., 1.), 'body_left': (-1., 0.),
               'metric_point_error_m': 0., 'body_frame_error_degrees': 0.,
               'evidence': {key: {'validated': True, 'reference': 'Synthetic exact construction, not real evidence.'}
                            for key in CONDITIONS}}
    yaw = math.radians(paired_yaw_degrees)
    feet = []
    for side, x, direction in [('left', -.25, -1.), ('right', .25, 1.)]:
        heel = (x, 0.)
        toe = (x+direction*.25*math.sin(yaw), .25*math.cos(yaw))
        feet.append({'side': side, 'heel_px': transform(plane_to_image, heel),
                     'foot_index_px': transform(plane_to_image, toe)})
    return context, {'context_id': context['context_id'], 'image_mapping': deepcopy(mapping)}, feet


def six_controls():
    rows = []
    for camera in (0, 30):
        for yaw in (0, 15, -15):
            context, frame, feet = scene(camera, yaw)
            measured = []
            for foot in feet:
                result = recover_yaw(**foot, context=context, frame_context=frame)
                measured.append({'side': foot['side'], **result})
            rows.append({'camera_degrees': camera, 'expected_outward_yaw_degrees': yaw,
                         'results': measured})
    return rows
