"""PCA reference: train on normal FIT data; calibrate limits on normal CAL data."""

import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


class PCAReference:
    def __init__(self, explained_variance=0.95, alpha=0.05):
        if not 0 < alpha < 1:
            raise ValueError("alpha must be between 0 and 1")
        self.explained_variance = explained_variance
        self.alpha = alpha

    def fit(self, normal_fit):
        self.scaler = StandardScaler().fit(normal_fit)
        self.pca = PCA(n_components=self.explained_variance, svd_solver="full").fit(
            self.scaler.transform(normal_fit)
        )
        return self

    def scores(self, x):
        z = self.scaler.transform(x)
        pcs = self.pca.transform(z)
        t2 = (pcs**2 / np.maximum(self.pca.explained_variance_, 1e-12)).sum(axis=1)
        spe = ((z - self.pca.inverse_transform(pcs)) ** 2).sum(axis=1)
        return t2, spe

    def calibrate(self, normal_calibration):
        t2, spe = self.scores(normal_calibration)
        # Marginal alpha/2 per statistic; temporal dependence means this is
        # an empirical rule, NOT a guaranteed false-alarm rate in new runs.
        self.t2_limit = max(float(np.quantile(t2, 1 - self.alpha / 2)), 1e-12)
        self.spe_limit = max(float(np.quantile(spe, 1 - self.alpha / 2)), 1e-12)
        return self

    def alarm(self, x):
        t2, spe = self.scores(x)
        return (t2 > self.t2_limit) | (spe > self.spe_limit)
