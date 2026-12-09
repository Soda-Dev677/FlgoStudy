"""LargeST real-unit logger, adapted from Khang's result.zip (2026-12-07).

Keep the original overall metrics and add virtual_time plus test MAE at
horizons 3, 6 and 12. This is a library passed to flgo.init(Logger=...),
not a console entry point. Set LARGEST_DIR before importing this module,
as in Khang's original runner.
"""

import json
import math
import os

import torch
from torch.utils.data import DataLoader

from flgo.experiment.logger import BasicLogger


MAPE_MIN = float(os.environ.get("LARGEST_MAPE_MIN", 10.0))
EVAL_VAL = os.environ.get("LARGEST_EVAL_VAL", "0") == "1"
HORIZONS = (3, 6, 12)


def _find_data_dir():
    env = os.environ.get("LARGEST_DIR")
    cands = []
    if env:
        cands.append(env)
    cands += [
        os.path.join(os.getcwd(), "data", "ca", "2017_full"),
        os.path.join(os.getcwd(), "data", "ca", "2017"),
    ]
    for candidate in cands:
        if (os.path.exists(os.path.join(candidate, "report.json")) or
                os.path.exists(os.path.join(candidate, "cache_meta.json"))):
            return os.path.abspath(candidate)
    return None


def _load_scaler():
    """Use the same scaler lookup and precedence as Khang's original logger."""
    directory = _find_data_dir()
    if directory is None:
        raise FileNotFoundError(
            "Khong tim thay thu muc du lieu. Dat bien moi truong LARGEST_DIR.")
    for name, mean_key, std_key in (("cache_meta.json", "mean", "std"),
                                    ("report.json", "scaler_mean", "scaler_std")):
        path = os.path.join(directory, name)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as stream:
                meta = json.load(stream)
            if mean_key in meta and std_key in meta:
                return float(meta[mean_key]), float(meta[std_key])
    raise KeyError("Khong doc duoc mean/std trong {}".format(directory))


MEAN, STD = _load_scaler()


class RealUnitLogger(BasicLogger):
    """Overall metrics retain Khang's formulas; horizon MAE uses real units."""

    def initialize(self, *args, **kwargs):
        try:
            for client in self.participants:
                self.output["client_datavol"].append(len(client.train_data))
        except Exception:
            pass

    @torch.no_grad()
    def _evaluate(self, dataset):
        if dataset is None or len(dataset) == 0:
            return {}
        server = self.coordinator
        model = server.model
        device = server.device
        was_training = model.training
        model.eval()

        bs = int(min(self.option["test_batch_size"], len(dataset)))
        loader = DataLoader(dataset, batch_size=bs, shuffle=False, num_workers=0)

        sq_sum = 0.0
        abs_sum = 0.0
        count = 0
        ape_sum = 0.0
        ape_cnt = 0
        masked_out = 0
        horizon_abs_sum = {h: 0.0 for h in HORIZONS}
        horizon_count = {h: 0 for h in HORIZONS}

        try:
            for batch in loader:
                x, y = batch[0].to(device), batch[1].to(device)
                pred = model(x)
                if y.ndim != 4 or y.shape[1] != 12 or y.shape[-1] != 1:
                    raise ValueError(
                        "LargeST logger expects labels [batch, 12, K, 1]; "
                        f"received {tuple(y.shape)}.")
                if pred.shape != y.shape:
                    raise ValueError(
                        f"Prediction shape {tuple(pred.shape)} != labels {tuple(y.shape)}.")

                # Preserve the original overall reductions and MAPE mask.
                diff = pred - y
                sq_sum += float((diff * diff).sum())
                abs_sum += float(diff.abs().sum())
                count += int(y.numel())

                y_real = y * STD + MEAN
                keep = y_real.abs() >= MAPE_MIN
                masked_out += int((~keep).sum())
                if bool(keep.any()):
                    rel = (diff.abs() * STD) / y_real.abs().clamp(min=1e-6)
                    ape_sum += float(rel[keep].sum())
                    ape_cnt += int(keep.sum())

                # Each denominator counts only that horizon, including a short
                # final batch. Do not average batch means or apply the MAPE mask.
                for horizon in HORIZONS:
                    error = diff[:, horizon - 1, :, :]
                    horizon_abs_sum[horizon] += float(error.abs().sum())
                    horizon_count[horizon] += int(error.numel())
        finally:
            if was_training:
                model.train()

        mse = sq_sum / max(1, count)
        mae = abs_sum / max(1, count)
        metrics = {
            "mse": mse,
            "mae": mae,
            "rmse_real": math.sqrt(mse) * STD,
            "mae_real": mae * STD,
            "mape_real": 100.0 * ape_sum / max(1, ape_cnt),
            "mape_kept_ratio": 1.0 - masked_out / max(1, count),
        }
        for horizon in HORIZONS:
            metrics[f"mae_h{horizon}"] = (
                horizon_abs_sum[horizon] / max(1, horizon_count[horizon]) * STD)
        return metrics

    def log_once(self, *args, **kwargs):
        virtual_time = self.clock.current_time
        self.info("Current_time:{}".format(virtual_time))
        self.output["time"].append(virtual_time)
        self.output["virtual_time"].append(virtual_time)

        metrics = self._evaluate(getattr(self.coordinator, "test_data", None))
        for key, value in metrics.items():
            # The task specifies unprefixed horizon keys for TEST metrics.
            output_key = key if key in ("mae_h3", "mae_h6", "mae_h12") else "test_" + key
            self.output[output_key].append(value)

        if EVAL_VAL:
            metrics_val = self._evaluate(getattr(self.coordinator, "val_data", None))
            for key, value in metrics_val.items():
                self.output["val_" + key].append(value)

        self.show_current_output()
