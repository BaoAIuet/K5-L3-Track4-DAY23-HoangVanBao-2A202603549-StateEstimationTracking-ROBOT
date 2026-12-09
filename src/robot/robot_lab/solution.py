"""Day 23 · Robot · các hàm bạn viết (TODO 1-8).

Mỗi TODO là một hàm nhỏ (5-20 dòng). ``tracker.py`` (given) gọi các hàm này theo đúng
vòng lặp tracking-by-detection: predict → (bù chuyển động camera) → cost → gán → update →
vòng đời. Chạy test của từng TODO: ``python -m pytest -q tests -k todo1``.

Quy ước trong file này
* Box ảnh: ``[x1, y1, x2, y2]`` (pixel). Trạng thái KF của một track:
  ``x = [cx, cy, w, h, vcx, vcy, vw, vh]`` (tâm, kích thước, và vận tốc của chúng, px và px/s).
* Phép đo: ``z = [cx, cy, w, h]``, nên ``H = [I4 | 0]``.
* Cost càng nhỏ càng giống. ``INF_COST`` nghĩa là "cặp này bị gate loại, không được ghép".
"""
from __future__ import annotations

import numpy as np

INF_COST = 1e6

__all__ = ["kf_predict", "kf_update", "iou_cost", "associate", "lifecycle_step", "two_stage_associate",
           "fuse_appearance", "ema_update", "cmc_warp", "INF_COST"]


# ----------------------------------------------------------------------------- TODO 1
def kf_predict(x, P, dt, sigma_a):
    """Bước predict của Kalman filter với mô hình vận tốc không đổi (CV), số chiều bất kỳ.

    Trạng thái gồm ``n`` đại lượng vị trí rồi ``n`` vận tốc tương ứng: ``x = [p (n), v (n)]``.
    Mô hình: ``p' = p + v dt``, ``v' = v`` và một gia tốc trắng chưa biết, độ lệch chuẩn
    ``sigma_a`` mỗi trục (discrete white-noise acceleration).

    * ``F = [[I, dt I], [0, I]]``
    * ``G = [[dt^2/2 I], [dt I]]`` (2n x n), ``Q = G diag(sigma_a^2) G^T``
    * ``x' = F x``, ``P' = F P F^T + Q``

    Args:
        x: (2n,) trạng thái. P: (2n, 2n) hiệp phương sai. dt: bước thời gian (s).
        sigma_a: số hoặc mảng (n,) độ lệch chuẩn gia tốc mỗi trục.

    Returns:
        ``(x_pred, P_pred)``, mảng mới (không sửa ``x``, ``P`` đầu vào).
    """
    # >>> TODO 1
    x = np.asarray(x, dtype=float)
    P = np.asarray(P, dtype=float)
    n = x.size // 2
    axes = np.arange(n)
    F = np.eye(x.size)
    F[axes, n + axes] = dt
    sigma_a = np.asarray(sigma_a, dtype=float)
    sigma_a = np.full(n, float(sigma_a)) if sigma_a.ndim == 0 else sigma_a.reshape(n)
    G = np.vstack([0.5 * dt ** 2 * np.eye(n), dt * np.eye(n)])
    Q = (G * sigma_a ** 2) @ G.T
    x_pred = F @ x
    P_pred = F @ P @ F.T + Q
    return x_pred, 0.5 * (P_pred + P_pred.T)
    # <<< TODO 1


# ----------------------------------------------------------------------------- TODO 2
def kf_update(x, P, z, R, H):
    """Bước update: trộn dự đoán với phép đo theo độ bất định của từng bên.

    * innovation ``y = z - H x``, ``S = H P H^T + R``, gain ``K = P H^T S^-1``
    * ``x' = x + K y``
    * dạng Joseph: ``P' = (I - K H) P (I - K H)^T + K R K^T`` (luôn đối xứng, xác định dương)
    * ``NIS = y^T S^-1 y``: nếu bộ lọc trung thực, trung bình NIS ≈ số chiều của z.

    Returns:
        ``(x_new, P_new, nis)``.
    """
    # >>> TODO 2
    x = np.asarray(x, dtype=float)
    P = np.asarray(P, dtype=float)
    z = np.asarray(z, dtype=float)
    R = np.asarray(R, dtype=float)
    H = np.asarray(H, dtype=float)
    y = z - H @ x
    S = H @ P @ H.T + R
    K = np.linalg.solve(S.T, (P @ H.T).T).T
    x_new = x + K @ y
    I = np.eye(P.shape[0])
    A = I - K @ H
    P_new = A @ P @ A.T + K @ R @ K.T
    P_new = 0.5 * (P_new + P_new.T)
    nis = float(y @ np.linalg.solve(S, y))
    return x_new, P_new, nis
    # <<< TODO 2


# ----------------------------------------------------------------------------- TODO 3
def iou_cost(track_boxes, det_boxes, min_iou=0.2):
    """Ma trận cost ``1 - IoU`` giữa box dự đoán của track và box detection, có gate.

    ``IoU = diện tích giao / diện tích hợp``. Cặp có ``IoU < min_iou`` nhận ``INF_COST``.

    Args:
        track_boxes: (T, 4). det_boxes: (D, 4). Box ``[x1, y1, x2, y2]``.

    Returns:
        (T, D) cost.
    """
    # >>> TODO 3
    track_boxes = np.asarray(track_boxes, dtype=float).reshape(-1, 4)
    det_boxes = np.asarray(det_boxes, dtype=float).reshape(-1, 4)
    top_left = np.maximum(track_boxes[:, None, :2], det_boxes[None, :, :2])
    bottom_right = np.minimum(track_boxes[:, None, 2:], det_boxes[None, :, 2:])
    intersection = np.maximum(bottom_right - top_left, 0.0).prod(axis=2)
    track_areas = np.maximum(track_boxes[:, 2:] - track_boxes[:, :2], 0.0).prod(axis=1)
    det_areas = np.maximum(det_boxes[:, 2:] - det_boxes[:, :2], 0.0).prod(axis=1)
    union = track_areas[:, None] + det_areas[None, :] - intersection
    iou = np.divide(intersection, union, out=np.zeros_like(union), where=union > 0)
    return np.where(iou >= min_iou, 1.0 - iou, INF_COST)
    # <<< TODO 3


# ----------------------------------------------------------------------------- TODO 4
def associate(cost, method="hungarian", max_cost=INF_COST / 2):
    """Gán track ↔ detection một-một từ ma trận cost.

    * ``"hungarian"``: trong các cặp qua gate, ghép **được nhiều cặp nhất**, rồi tổng cost nhỏ nhất. Cách làm:
      thay mọi ô ``> max_cost`` bằng ``INF_COST`` *trước* khi gọi ``linear_sum_assignment`` (đã cho),
      rồi bỏ các cặp vẫn ``> max_cost``. (Lọc *sau* khi giải sẽ mất cặp hợp lệ: thử ``[[.49, .51], [0, .49]]``
      với ``max_cost = .5``.)
    * ``"greedy"``: lặp: lấy cặp còn lại có cost nhỏ nhất, ghép, bỏ hàng và cột đó.
    * Cặp có ``cost > max_cost`` không bao giờ được ghép (đó là gate).

    Returns:
        ``(matches, unmatched_rows, unmatched_cols)``: ``matches`` là list ``(row, col)``
        tăng dần theo ``row``; hai list còn lại tăng dần.
    """
    from day23_common.assign import linear_sum_assignment
    # >>> TODO 4
    cost = np.asarray(cost, dtype=float)
    if cost.ndim != 2:
        raise ValueError("cost must be a 2-D array")
    n_rows, n_cols = cost.shape
    if n_rows == 0:
        return [], [], list(range(n_cols))
    if n_cols == 0:
        return [], list(range(n_rows)), []

    valid = np.isfinite(cost) & (cost < INF_COST) & (cost <= max_cost)
    if method == "greedy":
        rows, cols = np.nonzero(valid)
        candidates = sorted((cost[i, j], int(i), int(j)) for i, j in zip(rows, cols))
        used_r, used_c = set(), set()
        matches = []
        for _, i, j in candidates:
            if i not in used_r and j not in used_c:
                used_r.add(i)
                used_c.add(j)
                matches.append((i, j))
    elif method == "hungarian":
        # Chặn tổng cost hợp lệ để một ô bị gate luôn đắt hơn mọi chênh lệch giữa các phép gán.
        scale = max(1.0, np.max(np.abs(cost[valid]), initial=0.0))
        penalty = max(INF_COST, 2 * min(n_rows, n_cols) + 1)
        gated = np.full(cost.shape, penalty, dtype=float)
        gated[valid] = cost[valid] / scale
        rows, cols = linear_sum_assignment(gated)
        matches = [(int(i), int(j)) for i, j in zip(rows, cols) if valid[i, j]]
    else:
        raise ValueError("method must be 'hungarian' or 'greedy'")

    matched_r = {i for i, _ in matches}
    matched_c = {j for _, j in matches}
    unmatched_rows = [i for i in range(n_rows) if i not in matched_r]
    unmatched_cols = [j for j in range(n_cols) if j not in matched_c]
    matches.sort(key=lambda pair: pair[0])
    return matches, unmatched_rows, unmatched_cols
    # <<< TODO 4


# ----------------------------------------------------------------------------- TODO 5
def lifecycle_step(track, matched, n_init=3, max_age=30):
    """Cập nhật vòng đời của một track sau một khung (sửa tại chỗ và trả lại ``track``).

    ``track`` có ``state`` ∈ {"tentative", "confirmed", "deleted"}, ``hits`` (số lần được ghép)
    và ``time_since_update`` (số khung liên tiếp không được ghép).

    * Được ghép: ``hits += 1``, ``time_since_update = 0``; track "tentative" đủ ``n_init``
      lần ghép thì thành "confirmed".
    * Không được ghép: ``time_since_update += 1``; track "tentative" bị xoá ngay (DeepSORT);
      track "confirmed" bị xoá khi ``time_since_update > max_age``.
    """
    # >>> TODO 5
    if matched:
        track["hits"] = int(track.get("hits", 0)) + 1
        track["time_since_update"] = 0
        if track["state"] == "tentative" and track["hits"] >= n_init:
            track["state"] = "confirmed"
    else:
        track["time_since_update"] = int(track.get("time_since_update", 0)) + 1
        if track["state"] == "tentative":
            track["state"] = "deleted"
        elif track["state"] == "confirmed" and track["time_since_update"] > max_age:
            track["state"] = "deleted"
    return track
    # <<< TODO 5


# ----------------------------------------------------------------------------- TODO 6
def two_stage_associate(cost_fn, track_idx, det_scores, high=0.6, low=0.1, method="hungarian",
                        max_cost_1=0.8, max_cost_2=0.5):
    """Ghép hai tầng kiểu ByteTrack: detection điểm thấp vẫn có giá trị.

    1. Tầng 1: mọi track trong ``track_idx`` với detection có ``score >= high``,
       gate ``max_cost_1``.
    2. Tầng 2: track còn lại của tầng 1 với detection ``low <= score < high``, gate chặt hơn
       ``max_cost_2`` (detection điểm thấp dễ là nhiễu, nên chỉ nhận khi rất khớp).
    3. Detection điểm thấp không được ghép thì bỏ (không sinh track mới).

    Args:
        cost_fn: ``cost_fn(tracks: list[int], dets: list[int]) -> (len(tracks), len(dets))``.
        track_idx: list chỉ số track tham gia. det_scores: (D,) điểm của mọi detection.

    Returns:
        ``(matches, unmatched_tracks, unmatched_high_dets)`` theo chỉ số gốc (không phải chỉ số
        trong list con); ``matches`` là list ``(track, det)``.
    """
    # >>> TODO 6
    track_idx = list(track_idx)
    det_scores = np.asarray(det_scores, dtype=float)
    high_dets = np.flatnonzero(det_scores >= high).tolist()
    low_dets = np.flatnonzero((det_scores >= low) & (det_scores < high)).tolist()

    matches = []
    remaining_tracks = track_idx
    remaining_high = high_dets
    if track_idx and high_dets:
        pairs, rows, cols = associate(cost_fn(track_idx, high_dets), method, max_cost_1)
        matches.extend((track_idx[i], high_dets[j]) for i, j in pairs)
        remaining_tracks = [track_idx[i] for i in rows]
        remaining_high = [high_dets[j] for j in cols]

    if remaining_tracks and low_dets:
        pairs, rows, _ = associate(cost_fn(remaining_tracks, low_dets), method, max_cost_2)
        matches.extend((remaining_tracks[i], low_dets[j]) for i, j in pairs)
        remaining_tracks = [remaining_tracks[i] for i in rows]

    return sorted(matches), sorted(remaining_tracks), remaining_high
    # <<< TODO 6


# ----------------------------------------------------------------------------- TODO 7
def fuse_appearance(iou_c, track_emb, det_emb, proximity=0.5, app_thresh=0.25):
    """Trộn cost vị trí (1 - IoU) với cost ngoại hình theo luật của BoT-SORT.

    ``d_app = 1 - cos(track_emb, det_emb)`` (vector đã chuẩn hoá độ dài 1).
    * ``d_app`` bị đặt = 1 (vô dụng) khi ``d_app > app_thresh`` **hoặc** ``iou_c > proximity``
      (hai box ở quá xa nhau thì không tin ngoại hình);
    * còn lại ``d_app = d_app / 2``;
    * ``cost = min(iou_c, d_app)``. Giữ ``INF_COST`` của ``iou_c`` nếu gate IoU đã loại cặp đó.

    Args:
        iou_c: (T, D) cost từ TODO 3. track_emb: (T, E). det_emb: (D, E).
    """
    # >>> TODO 7
    iou_c = np.asarray(iou_c, dtype=float)
    track_emb = np.asarray(track_emb, dtype=float)
    det_emb = np.asarray(det_emb, dtype=float)
    if not iou_c.size:
        return iou_c.copy()
    te = track_emb / np.maximum(np.linalg.norm(track_emb, axis=1, keepdims=True), 1e-12)
    de = det_emb / np.maximum(np.linalg.norm(det_emb, axis=1, keepdims=True), 1e-12)
    d_app = 1.0 - te @ de.T
    use_appearance = (iou_c < INF_COST) & (iou_c <= proximity) & (d_app <= app_thresh)
    return np.where(use_appearance, np.minimum(iou_c, d_app / 2.0), iou_c)
    # <<< TODO 7


def ema_update(track_emb, det_emb, alpha=0.9):
    """Cập nhật đặc trưng ngoại hình của track: ``e = alpha e + (1 - alpha) f``, rồi chuẩn hoá.

    Track chưa có đặc trưng (``track_emb is None``) lấy ``det_emb``. Kết quả luôn được chuẩn hoá về độ dài 1,
    kể cả lần đầu. (Thuộc TODO 7.)
    """
    # >>> TODO 7b
    det_emb = np.asarray(det_emb, dtype=float)
    if track_emb is None:
        e = det_emb.copy()
    else:
        e = alpha * np.asarray(track_emb, dtype=float) + (1.0 - alpha) * det_emb
    norm = float(np.linalg.norm(e))
    if norm == 0:
        return e
    return e / norm
    # <<< TODO 7b


# ----------------------------------------------------------------------------- TODO 8
def cmc_warp(x, Hmat):
    """Bù chuyển động camera: dời tâm box dự đoán theo homography ``Hmat`` (3x3).

    Robot quay → cả ảnh trượt ngang. ``Hmat`` (cho sẵn, từ yaw odometry) biến điểm ảnh khung
    trước sang khung này. Dời tâm ``(cx, cy)`` theo ``Hmat`` (toạ độ thuần nhất, chia cho
    thành phần thứ ba); giữ nguyên ``w, h`` và vận tốc. Trả trạng thái mới, không sửa ``x``.

    Đây là phép **xấp xỉ chỉ dời tâm** (đủ cho cú quay nhỏ mỗi khung). BoT-SORT dời cả trạng thái và
    hiệp phương sai theo phép biến đổi ảnh ước lượng từ feature; ở đây yaw lấy từ odometry.
    """
    # >>> TODO 8
    x = np.asarray(x, dtype=float)
    Hmat = np.asarray(Hmat, dtype=float)
    y = x.copy()
    cx, cy = x[0], x[1]
    p = Hmat @ np.array([cx, cy, 1.0], dtype=float)
    if abs(p[2]) < 1e-12:
        return y
    y[0:2] = p[:2] / p[2]
    return y
    # <<< TODO 8


# ============================================================================= BONUS (không bắt buộc)
def reid_lookup(gallery, det_emb, max_dist=0.15):
    """BONUS · Re-ID dài hạn: người ra khỏi khung hình rồi quay lại có lấy lại được ID cũ không?

    ``gallery`` là list ``(track_id, emb)`` của các track "confirmed" đã bị xoá gần đây (đặc trưng EMA,
    độ dài 1). Tìm phần tử có ``1 - cos(emb, det_emb)`` nhỏ nhất; trả ``track_id`` nếu khoảng cách đó
    ``<= max_dist``, ngược lại ``None``. Bật bằng ``Config(appearance=True, reid_memory=...)``.
    Cảnh báo: hai người mặc giống nhau sẽ bị nhận nhầm. Đo cả IDSW lẫn HOTA trước khi kết luận.
    """
    # >>> BONUS
    det_emb = np.asarray(det_emb, dtype=float)
    det_norm = float(np.linalg.norm(det_emb))
    if not gallery or det_norm == 0:
        return None
    det_unit = det_emb / det_norm
    best_id = None
    best_dist = float("inf")
    for track_id, emb in gallery:
        emb = np.asarray(emb, dtype=float)
        emb_norm = float(np.linalg.norm(emb))
        if emb_norm == 0:
            continue
        dist = float(1.0 - np.dot(emb / emb_norm, det_unit))
        if dist < best_dist:
            best_dist = dist
            best_id = track_id
    return best_id if best_dist <= max_dist else None
    # <<< BONUS
