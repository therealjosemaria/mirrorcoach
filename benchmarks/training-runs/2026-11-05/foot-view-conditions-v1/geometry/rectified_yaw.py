"""Conditional plane-rectified yaw arithmetic, isolated from coaching policy."""
import math

TOLERANCE_DEGREES = 1e-8
EPSILON = 1e-12
CONDITIONS = ('metric_rectification', 'endpoints_on_plane', 'body_frame',
              'foot_identity', 'lens_transform', 'uncertainty')


def reject(reason):
    return {'status': 'rejected', 'reason': reason}


def determinant(matrix):
    a, b, c = matrix
    return (a[0]*(b[1]*c[2]-b[2]*c[1])
            - a[1]*(b[0]*c[2]-b[2]*c[0])
            + a[2]*(b[0]*c[1]-b[1]*c[0]))


def inverse(matrix):
    det = determinant(matrix)
    if abs(det) <= EPSILON:
        raise ValueError('Singular homography')
    cofactors = []
    for row in range(3):
        cofactors.append([])
        for col in range(3):
            minor = [[matrix[i][j] for j in range(3) if j != col]
                     for i in range(3) if i != row]
            cofactors[row].append((-1)**(row+col)*(minor[0][0]*minor[1][1]-minor[0][1]*minor[1][0]))
    return [[cofactors[col][row]/det for col in range(3)] for row in range(3)]


def transform(matrix, point):
    xyz = [sum(row[i]*value for i, value in enumerate((*point, 1.))) for row in matrix]
    if abs(xyz[2]) <= EPSILON:
        raise ValueError('Point at homography horizon')
    return (xyz[0]/xyz[2], xyz[1]/xyz[2])


def finite_pair(value):
    return (isinstance(value, (list, tuple)) and len(value) == 2
            and all(isinstance(x, (int, float)) and math.isfinite(x) for x in value))


def recover_yaw(heel_px, foot_index_px, side, context, frame_context):
    """Trust only explicit validated-input premises; never authenticate them here.

    context references are caller assertions of independently obtained evidence.
    The helper checks presence and consistency, not the truth of that evidence.
    """
    if not isinstance(context, dict) or not isinstance(frame_context, dict):
        return reject('Missing calibration or frame context')
    evidence = context.get('evidence', {})
    for condition in CONDITIONS:
        row = evidence.get(condition, {})
        if row.get('validated') is not True or not isinstance(row.get('reference'), str) or not row['reference'].strip():
            return reject('Missing independently validated ' + condition)
    if side not in ('left', 'right'):
        return reject('Unknown foot identity')
    if (not context.get('context_id') or context['context_id'] != frame_context.get('context_id')
            or context.get('image_mapping') != frame_context.get('image_mapping')):
        return reject('Camera or delivered-image mapping mismatch')
    mapping = context.get('image_mapping', {})
    required = ('camera_id', 'image_size', 'crop_xywh', 'resize_wh', 'pixel_aspect_ratio',
                'mirrored', 'rotation_degrees', 'lens_treatment')
    if any(key not in mapping for key in required) or mapping.get('lens_treatment') in (None, '', 'unknown'):
        return reject('Unknown camera, lens or transform mapping')
    size = mapping['image_size']
    if not finite_pair(size) or min(size) <= 0 or context.get('metric_unit') != 'm':
        return reject('Unknown raster or metric units')
    if not all(finite_pair(p) for p in (heel_px, foot_index_px)):
        return reject('Finite delivered-pixel endpoints required')
    if not all(0 <= p[0] <= size[0] and 0 <= p[1] <= size[1] for p in (heel_px, foot_index_px)):
        return reject('Endpoints outside declared raster')
    matrix = context.get('image_to_metric_plane')
    if (not isinstance(matrix, (tuple, list)) or len(matrix) != 3
            or any(not isinstance(row, (tuple, list)) or len(row) != 3 for row in matrix)
            or not all(isinstance(v, (int, float)) and math.isfinite(v) for row in matrix for v in row)):
        return reject('Invalid metric plane homography')
    scale = max(abs(v) for row in matrix for v in row)
    if scale == 0:
        return reject('Singular metric plane homography')
    scaled = [[v/scale for v in row] for row in matrix]
    if abs(determinant(scaled)) <= EPSILON:
        return reject('Singular metric plane homography')
    forward, left = context.get('body_forward'), context.get('body_left')
    if not all(finite_pair(v) for v in (forward, left)):
        return reject('Unknown body frame')
    dot = lambda a, b: sum(x*y for x, y in zip(a, b))
    if (abs(dot(forward, forward)-1) > 1e-8 or abs(dot(left, left)-1) > 1e-8
            or abs(dot(forward, left)) > 1e-8 or forward[0]*left[1]-forward[1]*left[0] <= 0):
        return reject('Body frame must be orthonormal with declared plane handedness')
    point_error = context.get('metric_point_error_m')
    body_error = context.get('body_frame_error_degrees')
    if any(not isinstance(x, (int, float)) or not math.isfinite(x) or x < 0 for x in (point_error, body_error)):
        return reject('Missing finite validated uncertainty bound')
    try:
        heel = transform(matrix, heel_px)
        toe = transform(matrix, foot_index_px)
    except ValueError as exc:
        return reject(str(exc))
    vector = (toe[0]-heel[0], toe[1]-heel[1])
    length = math.hypot(*vector)
    if length <= EPSILON or 2*point_error >= length:
        return reject('Degenerate axis or uncertainty too large to bound direction')
    if dot(vector, forward) <= 0:
        return reject('Foot axis not in declared forward-facing domain')
    signed = math.degrees(math.atan2(dot(vector, left), dot(vector, forward)))
    outward = signed if side == 'left' else -signed
    # Each endpoint has Euclidean plane error <=e: vector error <=2e.
    # The tangent angle to that error ball is asin(2e/observed_length).
    error = math.degrees(math.asin(2*point_error/length)) + body_error
    interval = (outward-error, outward+error)
    relation = ('outward' if interval[0] > TOLERANCE_DEGREES else
                'inward' if interval[1] < -TOLERANCE_DEGREES else 'parallel_or_uncertain')
    return {'status': 'measured', 'signed_yaw_degrees': signed,
            'outward_yaw_degrees': outward, 'outward_interval_degrees': interval,
            'direction_bound_degrees': error, 'relation': relation,
            'conditions': 'Supplied independently validated geometry/bounds, not automatically verified.',
            'meaning': 'Conditional geometric direction only, not recommended posture or coaching.'}
