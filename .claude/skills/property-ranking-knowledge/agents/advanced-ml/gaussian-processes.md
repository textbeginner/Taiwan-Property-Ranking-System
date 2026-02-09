# Gaussian Processes

Principled uncertainty quantification for property price prediction.

## Why GPs for Property Prediction

### Advantages
1. **Principled Uncertainty**: Natural confidence intervals
2. **Works with Small Data**: Effective with few observations
3. **Non-parametric**: Flexible function approximation
4. **Interpretable Kernels**: Encode domain knowledge

### Limitations
1. **Scalability**: O(n³) for exact GP, need approximations
2. **Kernel Selection**: Requires domain expertise
3. **Computation**: Slower than tree-based methods

## Core Concepts

### GP Definition
```
f(x) ~ GP(m(x), k(x, x'))

where:
- m(x) = mean function (often 0 or linear)
- k(x, x') = kernel/covariance function
```

### Posterior Prediction
```python
import numpy as np
from scipy.linalg import cho_solve, cho_factor

def gp_predict(X_train, y_train, X_test, kernel, noise=1e-6):
    """Gaussian Process prediction."""
    K = kernel(X_train, X_train)
    K_star = kernel(X_train, X_test)
    K_ss = kernel(X_test, X_test)

    # Add noise for numerical stability
    K_noisy = K + noise * np.eye(len(K))

    # Cholesky decomposition
    L = cho_factor(K_noisy)

    # Posterior mean
    alpha = cho_solve(L, y_train)
    mu = K_star.T @ alpha

    # Posterior variance
    v = cho_solve(L, K_star)
    var = np.diag(K_ss) - np.sum(K_star * v, axis=0)

    return mu, np.sqrt(np.maximum(var, 0))
```

## Kernels for Property Data

### Squared Exponential (RBF)
```python
def rbf_kernel(X1, X2, length_scale=1.0, variance=1.0):
    """Smooth kernel for continuous features."""
    dist_sq = np.sum((X1[:, None] - X2[None, :]) ** 2, axis=-1)
    return variance * np.exp(-0.5 * dist_sq / length_scale ** 2)
```

### Matérn Kernel
```python
from scipy.special import gamma, kv

def matern_kernel(X1, X2, length_scale=1.0, nu=2.5):
    """Less smooth, often more realistic."""
    dist = np.sqrt(np.sum((X1[:, None] - X2[None, :]) ** 2, axis=-1))

    if nu == 0.5:  # Exponential
        return np.exp(-dist / length_scale)
    elif nu == 1.5:
        sqrt3 = np.sqrt(3)
        return (1 + sqrt3 * dist / length_scale) * \
               np.exp(-sqrt3 * dist / length_scale)
    elif nu == 2.5:
        sqrt5 = np.sqrt(5)
        return (1 + sqrt5 * dist / length_scale +
                5 * dist ** 2 / (3 * length_scale ** 2)) * \
               np.exp(-sqrt5 * dist / length_scale)
```

### Composite Kernel for Properties
```python
class PropertyKernel:
    """Domain-specific kernel for property features."""

    def __init__(self):
        self.spatial_length = 0.5  # km
        self.area_length = 10.0    # ping
        self.age_length = 10.0     # years
        self.time_length = 365.0   # days

    def __call__(self, X1, X2):
        """Product of feature-specific kernels."""
        # Assume X columns: [lat, lon, area, age, days_since]

        # Spatial kernel (2D)
        spatial = self._matern(
            X1[:, :2], X2[:, :2],
            self.spatial_length
        )

        # Area kernel
        area = self._rbf_1d(X1[:, 2], X2[:, 2], self.area_length)

        # Age kernel
        age = self._rbf_1d(X1[:, 3], X2[:, 3], self.age_length)

        # Time decay kernel
        time = self._exp_decay(X1[:, 4], X2[:, 4], self.time_length)

        return spatial * area * age * time
```

## Sparse GP Approximations

### Inducing Points
```python
from sklearn.cluster import KMeans

class SparseGP:
    """Sparse GP with inducing points for scalability."""

    def __init__(self, n_inducing=100):
        self.n_inducing = n_inducing
        self.Z = None  # Inducing points

    def fit(self, X, y):
        """Fit sparse GP using FITC approximation."""
        # Select inducing points via K-means
        kmeans = KMeans(n_clusters=self.n_inducing)
        kmeans.fit(X)
        self.Z = kmeans.cluster_centers_

        # Compute kernel matrices
        Kzz = self.kernel(self.Z, self.Z)
        Kzx = self.kernel(self.Z, X)

        # FITC approximation
        Qff_diag = np.sum(Kzx * np.linalg.solve(Kzz, Kzx), axis=0)
        Kff_diag = self.kernel.diag(X)
        Lambda = np.diag(Kff_diag - Qff_diag + self.noise)

        # ... continue with FITC equations

    def predict(self, X_test):
        """Predict with uncertainty."""
        # O(nm²) instead of O(n³)
        pass
```

### Variational Inference
```python
# GPyTorch for scalable GPs
import gpytorch
import torch

class ExactGPModel(gpytorch.models.ExactGP):
    def __init__(self, train_x, train_y, likelihood):
        super().__init__(train_x, train_y, likelihood)
        self.mean_module = gpytorch.means.ConstantMean()
        self.covar_module = gpytorch.kernels.ScaleKernel(
            gpytorch.kernels.MaternKernel(nu=2.5)
        )

    def forward(self, x):
        mean = self.mean_module(x)
        covar = self.covar_module(x)
        return gpytorch.distributions.MultivariateNormal(mean, covar)


def train_gp(train_x, train_y, n_iterations=100):
    """Train GP with marginal likelihood optimization."""
    likelihood = gpytorch.likelihoods.GaussianLikelihood()
    model = ExactGPModel(train_x, train_y, likelihood)

    model.train()
    likelihood.train()

    optimizer = torch.optim.Adam(model.parameters(), lr=0.1)
    mll = gpytorch.mlls.ExactMarginalLogLikelihood(likelihood, model)

    for i in range(n_iterations):
        optimizer.zero_grad()
        output = model(train_x)
        loss = -mll(output, train_y)
        loss.backward()
        optimizer.step()

    return model, likelihood
```

## Property Prediction Application

### GP for Low-Data Regions
```python
class GPFallbackEstimator:
    """Use GP when kernel regression has low n_eff."""

    def __init__(self, n_eff_threshold=10):
        self.n_eff_threshold = n_eff_threshold
        self.gp_model = None

    def should_use_gp(self, kernel_result):
        """Determine if GP fallback needed."""
        return kernel_result["n_eff"] < self.n_eff_threshold

    def estimate(self, listing, transactions):
        # First try kernel regression
        kernel_result = self.kernel_estimate(listing, transactions)

        if self.should_use_gp(kernel_result):
            # Fallback to GP for principled uncertainty
            gp_result = self.gp_estimate(listing, transactions)

            return {
                "point": gp_result["mean"],
                "std": gp_result["std"],
                "method": "gaussian_process",
                "quality": "D",  # Low data
                "note": "GP used due to sparse local data"
            }

        return kernel_result
```

### Uncertainty Calibration
```python
def calibrate_gp_uncertainty(predictions, actuals):
    """Check if GP uncertainties are calibrated."""
    z_scores = (actuals - predictions["mean"]) / predictions["std"]

    # Should follow N(0, 1)
    coverage_68 = np.mean(np.abs(z_scores) < 1.0)
    coverage_95 = np.mean(np.abs(z_scores) < 1.96)

    print(f"68% interval coverage: {coverage_68:.1%} (target: 68%)")
    print(f"95% interval coverage: {coverage_95:.1%} (target: 95%)")

    # If undercoverage, scale uncertainties
    if coverage_95 < 0.90:
        scale_factor = np.std(z_scores)
        return scale_factor

    return 1.0
```

## Integration with Core System

### Hybrid Ensemble
```python
class HybridEnsemble:
    """Combine tree ensemble with GP."""

    def __init__(self):
        self.tree_ensemble = StackingEnsemble()
        self.gp = SparseGP(n_inducing=200)
        self.residual_gp = True

    def fit(self, X, y):
        # Train tree ensemble
        self.tree_ensemble.fit(X, y)
        tree_pred = self.tree_ensemble.predict(X)

        if self.residual_gp:
            # GP models residuals
            residuals = y - tree_pred
            self.gp.fit(X, residuals)

    def predict(self, X):
        tree_pred = self.tree_ensemble.predict(X)

        if self.residual_gp:
            residual_mean, residual_std = self.gp.predict(X)
            return {
                "mean": tree_pred + residual_mean,
                "std": residual_std,
                "tree_contribution": tree_pred,
                "gp_correction": residual_mean
            }

        return {"mean": tree_pred}
```

## Common Pitfalls

1. **Kernel Hyperparameters**: Must optimize, don't use defaults
2. **Numerical Stability**: Add jitter to diagonal
3. **Scalability**: Use sparse methods for n > 1000
4. **Input Normalization**: Standardize features
5. **Overfitting Lengthscales**: Regularize or use priors

## Related Topics

- `spatial-statistics.md` - Kriging (GP with spatial focus)
- `../ml-statistics/bayesian-statistics.md` - Bayesian foundations
- `../ml-statistics/confidence-intervals.md` - Uncertainty quantification
