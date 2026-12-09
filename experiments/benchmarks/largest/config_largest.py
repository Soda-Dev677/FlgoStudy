# -*- coding: utf-8 -*-
# Source: Khang's result.zip. Dataset/group/model logic retained; standalone diagnostics removed.
"""
config_largest.py  —  cau hinh benchmark LargeST cho FLGo
=========================================================
FLGo chi doc 4 thu tu file nay:
    train_data, val_data, test_data   (torch Dataset)
    get_model()                       (torch.nn.Module)

Thiet ke:
  - 1 client = 1 nhom 50 sensor LIEN NHAU ve chi so. 7883 sensor -> 158 client
    (client cuoi giu 33). Nho lien nhau nen lay du lieu bang phep cat lien tuc,
    chi doc dung 50 cot thay vi ca 7883 cot.
  - Moi mau: x = [12 buoc, K sensor, 3 kenh], y = [12 buoc, K sensor, 1].
    Kenh: 0 = luu luong (da chuan hoa), 1 = thoi diem trong ngay, 2 = ngay trong tuan.
  - Model dung chung trong so cho moi sensor (node-agnostic), nen K bang 50 hay 33
    deu chay duoc. Nho vay FedAvg cong binh quan duoc trong so giua cac client.
  - Du lieu doc bang memmap, nen RAM thap du file 1,1 GB.

LUU Y VE BATCH:
  batch hieu dung = batch_size x so sensor cua client.
  batch_size 32 voi 50 sensor = 1600 chuoi moi buoc. Dung batch lon hon se CHAM
  hon tren CPU, khong nhanh hon.
"""
import json
import os

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import ConcatDataset, Dataset

# ============================ CAU HINH ============================
GROUP_SIZE = int(os.environ.get("LARGEST_GROUP_SIZE", 50))   # so sensor moi client
EVAL_NODES = int(os.environ.get("LARGEST_EVAL_NODES", 100))  # so sensor de server danh gia
SEQ_X      = int(os.environ.get("LARGEST_SEQ_X", 12))
SEQ_Y      = int(os.environ.get("LARGEST_SEQ_Y", 12))
HIDDEN     = int(os.environ.get("LARGEST_HIDDEN", 64))
LAYERS     = int(os.environ.get("LARGEST_LAYERS", 2))
# ==================================================================


def _find_data_dir():
    """Tim thu muc chua his.npz. Uu tien bien moi truong LARGEST_DIR."""
    env = os.environ.get("LARGEST_DIR")
    cands = []
    if env:
        cands.append(env)
    here = os.path.dirname(os.path.abspath(__file__))
    cands += [
        os.path.join(os.getcwd(), "data", "ca", "2017_full"),
        os.path.join(here, "..", "data", "ca", "2017_full"),
        os.path.join(os.getcwd(), "data", "ca", "2017"),
    ]
    for c in cands:
        if os.path.exists(os.path.join(c, "his.npz")):
            return os.path.abspath(c)
    raise FileNotFoundError(
        "Khong tim thay his.npz. Dat bien moi truong LARGEST_DIR tro vao thu muc chua no.\n"
        "Da thu: " + " | ".join(os.path.abspath(c) for c in cands))


DATA_DIR = _find_data_dir()


def _load_arrays():
    """
    Doc du lieu. Lan dau tao ban cache .npy khong nen, de nhung lan sau
    mo bang memmap (RAM gan nhu bang 0).
    """
    cache = os.path.join(DATA_DIR, "data_f32.npy")
    meta_path = os.path.join(DATA_DIR, "cache_meta.json")

    if not os.path.exists(cache) or not os.path.exists(meta_path):
        print("[config] Tao cache memmap lan dau (chi mot lan) ...")
        with np.load(os.path.join(DATA_DIR, "his.npz"), allow_pickle=False) as f:
            data = f["data"].astype(np.float32)
            mean = float(f["mean"])
            std = float(f["std"])
            time = np.asarray(f["time"], dtype=np.int64)
        if data.ndim == 2:
            data = data[:, :, None]
        np.save(cache, data[:, :, :1])
        np.save(os.path.join(DATA_DIR, "time_cache.npy"), time)
        with open(meta_path, "w", encoding="utf-8") as fh:
            json.dump({"mean": mean, "std": std,
                       "shape": [int(x) for x in data[:, :, :1].shape]}, fh)
        del data

    with open(meta_path, "r", encoding="utf-8") as fh:
        meta = json.load(fh)
    data = np.load(cache, mmap_mode="r")
    time = np.load(os.path.join(DATA_DIR, "time_cache.npy"))
    return data, time, meta["mean"], meta["std"]


DATA, TIME, SCALER_MEAN, SCALER_STD = _load_arrays()
T_TOTAL, N_NODES = DATA.shape[0], DATA.shape[1]

# Hai kenh thoi gian: tinh lai tu moc thoi gian, khong luu trong file
_ts = TIME.astype("datetime64[ns]")
_sec_of_day = ((_ts - _ts.astype("datetime64[D]")) / np.timedelta64(1, "s")).astype(np.float32)
TOD = (_sec_of_day / 86400.0).astype(np.float32)
_days = _ts.astype("datetime64[D]").astype(np.int64)
DOW = (((_days + 4) % 7).astype(np.float32) / 7.0)      # 1970-01-01 la thu Nam

IDX_TRAIN = np.load(os.path.join(DATA_DIR, "idx_train.npy"))
IDX_VAL = np.load(os.path.join(DATA_DIR, "idx_val.npy"))
IDX_TEST = np.load(os.path.join(DATA_DIR, "idx_test.npy"))


# ----------------------------------------------------------------------
class WindowDataset(Dataset):
    """
    Cua so truot. x: [SEQ_X, K, 3], y: [SEQ_Y, K, 1].

    Hai cach lay du lieu:
      - col_slice=(c0, c1): cat lien tuc tren memmap, chi doc dung K cot.
        Dung cho client.
      - matrix=[T, K] trong RAM: dung cho tap danh gia cua server, vi cac cot
        danh gia nam rai rac nen khong cat lien tuc duoc.
    """

    def __init__(self, anchors, col_slice=None, matrix=None,
                 seq_x=SEQ_X, seq_y=SEQ_Y):
        if (col_slice is None) == (matrix is None):
            raise ValueError("Chon dung mot trong hai: col_slice hoac matrix.")
        self.anchors = np.asarray(anchors, dtype=np.int64)
        self.col_slice = col_slice
        self.matrix = matrix
        self.seq_x = seq_x
        self.seq_y = seq_y

    def __len__(self):
        return len(self.anchors)

    def _read(self, a, b):
        if self.matrix is not None:
            return self.matrix[a:b]
        c0, c1 = self.col_slice
        return np.array(DATA[a:b, c0:c1, 0], dtype=np.float32)

    def __getitem__(self, i):
        t = int(self.anchors[i])
        s = t - self.seq_x + 1
        flow = self._read(s, t + 1)                      # [L, K]
        K = flow.shape[1]
        x = np.empty((self.seq_x, K, 3), dtype=np.float32)
        x[:, :, 0] = flow
        x[:, :, 1] = TOD[s:t + 1][:, None]
        x[:, :, 2] = DOW[s:t + 1][:, None]
        y = self._read(t + 1, t + 1 + self.seq_y)        # [H, K]
        y = np.ascontiguousarray(y[:, :, None], dtype=np.float32)
        return torch.from_numpy(x), torch.from_numpy(y)


def _group_slices(n_nodes, size):
    """Moi client la mot doan chi so lien tuc -> cat lien tuc duoc."""
    return [(i, min(i + size, n_nodes)) for i in range(0, n_nodes, size)]


GROUPS = _group_slices(N_NODES, GROUP_SIZE)
EVAL_COLS = np.unique(np.linspace(0, N_NODES - 1, min(EVAL_NODES, N_NODES)).astype(np.int64))


def _eval_matrix():
    """Mang nho chi chua cac cot danh gia, nam trong RAM. Co cache tren dia."""
    cache = os.path.join(DATA_DIR, "eval_matrix_{}.npy".format(len(EVAL_COLS)))
    if not os.path.exists(cache):
        print("[config] Tao mang danh gia ({} sensor) lan dau ...".format(len(EVAL_COLS)))
        mat = np.ascontiguousarray(np.asarray(DATA[:, EVAL_COLS, 0], dtype=np.float32))
        np.save(cache, mat)
        return mat
    return np.load(cache)


EVAL_MATRIX = _eval_matrix()

# ---- 3 bien FLGo doc ----
train_data = ConcatDataset([WindowDataset(IDX_TRAIN, col_slice=g) for g in GROUPS])
val_data = WindowDataset(IDX_VAL, matrix=EVAL_MATRIX)
test_data = WindowDataset(IDX_TEST, matrix=EVAL_MATRIX)


# ----------------------------------------------------------------------
class NodeSharedGRU(nn.Module):
    """
    GRU dung chung trong so cho moi sensor.
    Vao : [B, L, K, C]  ->  Ra: [B, SEQ_Y, K, 1]
    Khong phu thuoc K, nen client 50 sensor va client 33 sensor dung cung model.
    """

    def __init__(self, in_ch=3, hidden=HIDDEN, layers=LAYERS, out_len=SEQ_Y):
        super().__init__()
        self.gru = nn.GRU(in_ch, hidden, num_layers=layers, batch_first=True)
        self.fc = nn.Linear(hidden, out_len)
        self.out_len = out_len

    def forward(self, x):
        B, L, K, C = x.shape
        z = x.permute(0, 2, 1, 3).reshape(B * K, L, C)      # [B*K, L, C]
        _, h = self.gru(z)                                   # [layers, B*K, H]
        out = self.fc(h[-1])                                 # [B*K, out_len]
        out = out.view(B, K, self.out_len).permute(0, 2, 1)  # [B, out_len, K]
        return out.unsqueeze(-1)                             # [B, out_len, K, 1]


def get_model(*args, **kwargs):
    return NodeSharedGRU()


# ----------------------------------------------------------------------
