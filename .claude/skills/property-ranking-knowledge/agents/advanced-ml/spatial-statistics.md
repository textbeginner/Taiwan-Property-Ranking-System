# Spatial Statistics

Geostatistical methods for property price surface estimation.

## Why Spatial Statistics

### Spatial Autocorrelation
Properties near each other tend to have similar prices. This violates
the independence assumption of standard regression.

```
Tobler's First Law of Geography:
"Everything is related to everything else,
but near things are more related than distant things."
```

### Applications in Property Valuation
- Price surface interpolation
- Neighborhood boundary detection
- Spatial clustering of value
- MRT/development impact analysis

## Variogram Analysis

### Empirical Variogram
```python
import numpy as np
from scipy.spatial.distance import pdist, squareform

def empirical_variogram(coords, values, n_bins=15, max_dist=None):
    """Compute empirical variogram from spatial data."""
    # Compute pairwise distances
    dists = squareform(pdist(coords))

    if max_dist is None:
        max_dist = np.max(dists) / 2

    # Compute squared differences
    n = len(values)
    sq_diffs = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            sq_diffs[i, j] = (values[i] - values[j]) ** 2

    # Bin distances
    bins = np.linspace(0, max_dist, n_bins + 1)
    bin_centers = (bins[:-1] + bins[1:]) / 2
    gamma = np.zeros(n_bins)
    counts = np.zeros(n_bins)

    for i in range(n):
        for j in range(i + 1, n):
            d = dists[i, j]
            if d < max_dist:
                bin_idx = np.digitize(d, bins) - 1
                if 0 <= bin_idx < n_bins:
                    gamma[bin_idx] += sq_diffs[i, j]
                    counts[bin_idx] += 1

    # Average semivariance
    valid = counts > 0
    gamma[valid] = gamma[valid] / (2 * counts[valid])

    return bin_centers, gamma, counts
```

### Variogram Models
```python
def spherical_variogram(h, nugget, sill, range_):
    """Spherical variogram model."""
    c = sill - nugget
    gamma = np.where(
        h <= range_,
        nugget + c * (1.5 * h / range_ - 0.5 * (h / range_) ** 3),
        sill
    )
    return np.where(h == 0, 0, gamma)


def exponential_variogram(h, nugget, sill, range_):
    """Exponential variogram model."""
    c = sill - nugget
    return np.where(
        h == 0, 0,
        nugget + c * (1 - np.exp(-3 * h / range_))
    )


def matern_variogram(h, nugget, sill, range_, nu=1.5):
    """Matérn variogram model."""
    from scipy.special import kv, gamma as gamma_func

    c = sill - nugget
    sqrt2nu = np.sqrt(2 * nu)

    # Handle h=0 separately
    result = np.zeros_like(h)
    nonzero = h > 0

    if np.any(nonzero):
        scaled = sqrt2nu * h[nonzero] / range_
        result[nonzero] = nugget + c * (
            1 - (2 ** (1 - nu) / gamma_func(nu)) *
            (scaled ** nu) * kv(nu, scaled)
        )

    return result
```

### Variogram Fitting
```python
from scipy.optimize import curve_fit

def fit_variogram(distances, semivariances, model="spherical"):
    """Fit variogram model to empirical data."""
    models = {
        "spherical": spherical_variogram,
        "exponential": exponential_variogram,
    }

    func = models[model]

    # Initial guesses
    nugget_init = semivariances[0]
    sill_init = np.max(semivariances)
    range_init = distances[np.argmax(semivariances > 0.95 * sill_init)]

    try:
        popt, pcov = curve_fit(
            func,
            distances,
            semivariances,
            p0=[nugget_init, sill_init, range_init],
            bounds=([0, 0, 0], [np.inf, np.inf, np.inf])
        )
        return {"nugget": popt[0], "sill": popt[1], "range": popt[2]}
    except RuntimeError:
        return None
```

## Kriging

### Ordinary Kriging
```python
import numpy as np

class OrdinaryKriging:
    """Ordinary Kriging for spatial interpolation."""

    def __init__(self, variogram_model="spherical"):
        self.variogram_model = variogram_model
        self.variogram_params = None
        self.coords = None
        self.values = None

    def fit(self, coords, values):
        """Fit variogram to training data."""
        self.coords = np.array(coords)
        self.values = np.array(values)

        # Compute empirical variogram
        dists, gamma, counts = empirical_variogram(
            self.coords, self.values
        )

        # Fit variogram model
        valid = counts > 10
        self.variogram_params = fit_variogram(
            dists[valid], gamma[valid], self.variogram_model
        )

    def predict(self, target_coords):
        """Predict value at target location."""
        target_coords = np.array(target_coords).reshape(1, -1)

        n = len(self.values)

        # Compute distances
        dists_to_data = np.sqrt(
            np.sum((self.coords - target_coords) ** 2, axis=1)
        )
        dists_between = squareform(pdist(self.coords))

        # Compute semivariances
        gamma_func = getattr(self, f"_{self.variogram_model}_variogram")
        gamma_data = gamma_func(dists_to_data, **self.variogram_params)
        Gamma = gamma_func(dists_between, **self.variogram_params)

        # Build kriging system
        # [Gamma  | 1] [w]   [gamma]
        # [1'    | 0] [mu] = [1    ]
        A = np.zeros((n + 1, n + 1))
        A[:n, :n] = Gamma
        A[n, :n] = 1
        A[:n, n] = 1

        b = np.zeros(n + 1)
        b[:n] = gamma_data
        b[n] = 1

        # Solve for weights
        x = np.linalg.solve(A, b)
        weights = x[:n]
        lagrange = x[n]

        # Prediction
        mean = np.dot(weights, self.values)

        # Kriging variance
        variance = lagrange + np.dot(weights, gamma_data)

        return {
            "mean": mean,
            "std": np.sqrt(max(0, variance)),
            "weights": weights
        }
```

### Universal Kriging
```python
class UniversalKriging:
    """Kriging with trend/drift component."""

    def __init__(self, drift="linear"):
        self.drift = drift
        self.variogram_params = None

    def _drift_matrix(self, coords):
        """Compute drift matrix."""
        n = len(coords)

        if self.drift == "constant":
            return np.ones((n, 1))
        elif self.drift == "linear":
            return np.column_stack([
                np.ones(n),
                coords[:, 0],  # x
                coords[:, 1],  # y
            ])
        elif self.drift == "quadratic":
            return np.column_stack([
                np.ones(n),
                coords[:, 0],
                coords[:, 1],
                coords[:, 0] ** 2,
                coords[:, 1] ** 2,
                coords[:, 0] * coords[:, 1],
            ])

    def fit(self, coords, values):
        """Fit with trend removal."""
        self.coords = np.array(coords)
        self.values = np.array(values)

        # Remove trend
        F = self._drift_matrix(self.coords)
        self.beta, _, _, _ = np.linalg.lstsq(F, self.values, rcond=None)
        residuals = self.values - F @ self.beta

        # Fit variogram to residuals
        dists, gamma, counts = empirical_variogram(
            self.coords, residuals
        )
        valid = counts > 10
        self.variogram_params = fit_variogram(
            dists[valid], gamma[valid]
        )
```

## Spatial Regression

### Spatial Lag Model
```python
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import spsolve

def spatial_lag_model(X, y, W):
    """
    Spatial Lag Model: y = rho * W @ y + X @ beta + epsilon

    W: spatial weights matrix (row-standardized)
    """
    from scipy.optimize import minimize_scalar

    n = len(y)

    def log_likelihood(rho):
        """Log-likelihood for given rho."""
        # (I - rho * W) @ y = X @ beta + epsilon
        Wy = W @ y
        y_lag = y - rho * Wy

        # OLS for beta
        beta = np.linalg.lstsq(X, y_lag, rcond=None)[0]
        residuals = y_lag - X @ beta
        sigma2 = np.var(residuals)

        # Log determinant of (I - rho * W)
        # Approximation for large matrices
        eigenvalues = np.real(np.linalg.eigvals(W.toarray() if hasattr(W, 'toarray') else W))
        log_det = np.sum(np.log(np.abs(1 - rho * eigenvalues)))

        ll = -n/2 * np.log(2 * np.pi * sigma2) + log_det - n/2
        return -ll  # Negative for minimization

    # Find optimal rho
    result = minimize_scalar(
        log_likelihood,
        bounds=(-0.99, 0.99),
        method='bounded'
    )
    rho_hat = result.x

    # Final estimates
    Wy = W @ y
    y_lag = y - rho_hat * Wy
    beta_hat = np.linalg.lstsq(X, y_lag, rcond=None)[0]

    return {"rho": rho_hat, "beta": beta_hat}
```

### Spatial Weights Matrix
```python
from scipy.spatial import KDTree

def create_spatial_weights(coords, k=5, threshold=None):
    """Create k-nearest neighbors spatial weights matrix."""
    n = len(coords)
    tree = KDTree(coords)

    # Find k nearest neighbors
    distances, indices = tree.query(coords, k=k+1)  # +1 for self

    W = np.zeros((n, n))
    for i in range(n):
        neighbors = indices[i, 1:]  # Exclude self
        dists = distances[i, 1:]

        if threshold:
            valid = dists < threshold
            neighbors = neighbors[valid]
            dists = dists[valid]

        if len(neighbors) > 0:
            # Distance-based weights
            weights = 1 / dists
            weights /= weights.sum()  # Row standardize
            W[i, neighbors] = weights

    return W
```

## Property-Specific Applications

### Price Surface Interpolation
```python
def create_price_surface(transactions, grid_size=100):
    """Create interpolated price surface for a region."""
    # Extract coordinates and prices
    coords = transactions[["lat", "lon"]].values
    prices = transactions["price_per_ping"].values

    # Create grid
    lat_range = np.linspace(coords[:, 0].min(), coords[:, 0].max(), grid_size)
    lon_range = np.linspace(coords[:, 1].min(), coords[:, 1].max(), grid_size)
    lat_grid, lon_grid = np.meshgrid(lat_range, lon_range)
    grid_points = np.column_stack([lat_grid.ravel(), lon_grid.ravel()])

    # Kriging interpolation
    kriging = OrdinaryKriging()
    kriging.fit(coords, prices)

    predictions = []
    for point in grid_points:
        pred = kriging.predict(point)
        predictions.append(pred["mean"])

    price_surface = np.array(predictions).reshape(grid_size, grid_size)

    return lat_range, lon_range, price_surface
```

### MRT Impact Analysis
```python
def analyze_mrt_impact(transactions, mrt_station, max_distance=1.0):
    """Analyze price gradient around MRT station."""
    from scipy.optimize import curve_fit

    # Calculate distances to MRT
    distances = haversine_distance(
        transactions[["lat", "lon"]].values,
        mrt_station
    )

    mask = distances < max_distance
    d = distances[mask]
    p = transactions.loc[mask, "price_per_ping"].values

    # Fit distance decay model
    def decay_model(d, base, premium, decay_rate):
        return base + premium * np.exp(-decay_rate * d)

    popt, pcov = curve_fit(
        decay_model, d, p,
        p0=[50, 10, 2],  # Initial guesses
        bounds=([0, 0, 0], [200, 50, 10])
    )

    return {
        "base_price": popt[0],
        "mrt_premium": popt[1],
        "decay_rate": popt[2],
        "half_distance": np.log(2) / popt[2]  # km
    }
```

## Common Pitfalls

1. **Anisotropy**: Price gradients may differ by direction
2. **Non-stationarity**: Different areas have different variograms
3. **Edge Effects**: Uncertainty increases at boundaries
4. **Scale Dependence**: Results depend on spatial resolution
5. **Temporal Mixing**: Don't mix transactions from different periods

## Related Topics

- `gaussian-processes.md` - GP theory (kriging is a GP)
- `../data-engineering/geospatial-processing.md` - Coordinate systems
- `../ml-statistics/kernel-regression.md` - Spatial kernel smoothing
