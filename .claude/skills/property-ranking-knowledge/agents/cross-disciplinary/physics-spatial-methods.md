# Physics-Inspired Spatial Methods

Applying physics concepts to property price modeling.

## Heat Diffusion for Price Smoothing

### The Analogy
- **Heat**: Property prices
- **Temperature gradient**: Price differences between areas
- **Conductivity**: Ease of price transmission
- **Heat sources**: Price-influencing factors (MRT, parks)

### Heat Equation
```
∂u/∂t = α∇²u + Q(x)

where:
- u(x,t) = price at location x, time t
- α = diffusion coefficient
- ∇² = Laplacian (spatial second derivative)
- Q(x) = source term (amenity effects)
```

### Implementation
```python
import numpy as np
from scipy.ndimage import laplace

def heat_diffusion_smooth(price_grid, alpha=0.1, n_iterations=10):
    """
    Smooth price surface using heat diffusion.

    Prices naturally "diffuse" from high to low areas over time.
    """
    u = price_grid.copy()

    for _ in range(n_iterations):
        # Laplacian approximation
        laplacian = laplace(u)

        # Heat equation update
        u = u + alpha * laplacian

    return u


def anisotropic_diffusion(price_grid, kappa=50, n_iterations=10):
    """
    Perona-Malik anisotropic diffusion.

    Smooths within homogeneous regions but preserves edges.
    Useful for price boundaries between neighborhoods.
    """
    u = price_grid.astype(float)

    for _ in range(n_iterations):
        # Compute gradients
        grad_n = np.roll(u, 1, axis=0) - u
        grad_s = np.roll(u, -1, axis=0) - u
        grad_e = np.roll(u, 1, axis=1) - u
        grad_w = np.roll(u, -1, axis=1) - u

        # Conduction coefficients (edge-stopping function)
        c_n = np.exp(-(grad_n / kappa) ** 2)
        c_s = np.exp(-(grad_s / kappa) ** 2)
        c_e = np.exp(-(grad_e / kappa) ** 2)
        c_w = np.exp(-(grad_w / kappa) ** 2)

        # Update
        u += 0.25 * (c_n * grad_n + c_s * grad_s + c_e * grad_e + c_w * grad_w)

    return u
```

### Application: Price Surface Interpolation
```python
def create_smooth_price_surface(transactions, grid_resolution=100):
    """Create smooth price surface from sparse transactions."""
    import scipy.interpolate as interp

    # Initial interpolation (RBF)
    rbf = interp.RBFInterpolator(
        transactions[["lat", "lon"]].values,
        transactions["price_per_ping"].values,
        kernel="thin_plate_spline"
    )

    # Create grid
    lat_range = np.linspace(
        transactions["lat"].min(),
        transactions["lat"].max(),
        grid_resolution
    )
    lon_range = np.linspace(
        transactions["lon"].min(),
        transactions["lon"].max(),
        grid_resolution
    )
    lat_grid, lon_grid = np.meshgrid(lat_range, lon_range)
    grid_points = np.column_stack([lat_grid.ravel(), lon_grid.ravel()])

    # Initial surface
    price_grid = rbf(grid_points).reshape(grid_resolution, grid_resolution)

    # Apply anisotropic diffusion for smoothing with edge preservation
    smoothed = anisotropic_diffusion(price_grid, kappa=30, n_iterations=20)

    return lat_range, lon_range, smoothed
```

## Wave Propagation for Price Shocks

### The Analogy
- **Wave**: Price changes spreading through market
- **Wave speed**: How fast changes propagate
- **Damping**: Price shock attenuation over distance
- **Reflection**: Price barriers (district boundaries)

### Damped Wave Equation
```python
def price_shock_propagation(source_location, grid_coords, shock_magnitude,
                             wave_speed=0.5, damping=0.1):
    """
    Model how a price shock (e.g., new MRT) propagates spatially.

    Uses damped wave equation:
    ∂²u/∂t² + 2β∂u/∂t = c²∇²u
    """
    distances = np.sqrt(
        (grid_coords[:, 0] - source_location[0]) ** 2 +
        (grid_coords[:, 1] - source_location[1]) ** 2
    )

    # Time for wave to reach each point
    arrival_time = distances / wave_speed

    # Damped amplitude
    amplitude = shock_magnitude * np.exp(-damping * distances)

    return amplitude, arrival_time
```

## Gravitational Models

### Spatial Interaction
```python
def gravity_model(origin_value, dest_values, distances, beta=1.0, gamma=2.0):
    """
    Gravity model for spatial interaction.

    Interaction = k * (Origin^β * Destination^β) / Distance^γ

    Application: How much a high-price area "pulls up" nearby prices.
    """
    interactions = []

    for dest_val, dist in zip(dest_values, distances):
        if dist > 0:
            interaction = (origin_value ** beta * dest_val ** beta) / (dist ** gamma)
            interactions.append(interaction)

    return np.array(interactions)


def price_gravity_influence(target_location, nearby_transactions, power=2.0):
    """
    Estimate price influence from nearby transactions using gravity model.
    """
    distances = calculate_distances(target_location, nearby_transactions)
    prices = nearby_transactions["price_per_ping"].values

    # Inverse distance weighting (IDW)
    weights = 1 / (distances ** power + 1e-6)
    weights /= weights.sum()

    influenced_price = np.sum(weights * prices)

    return influenced_price
```

## Potential Field Models

### Price as Potential Energy
```python
class PricePotentialField:
    """
    Model price surface as a potential field.

    - Low price areas = potential wells (attract buyers)
    - High price areas = potential peaks (repel buyers)
    - Gradient = direction of price change
    """

    def __init__(self, price_surface):
        self.surface = price_surface

    def gradient(self):
        """Compute price gradient (direction of steepest increase)."""
        grad_y, grad_x = np.gradient(self.surface)
        return grad_x, grad_y

    def gradient_magnitude(self):
        """Magnitude of price change."""
        gx, gy = self.gradient()
        return np.sqrt(gx**2 + gy**2)

    def find_local_minima(self):
        """Find undervalued pockets (local price minima)."""
        from scipy.ndimage import minimum_filter

        local_min = minimum_filter(self.surface, size=5)
        minima_mask = self.surface == local_min

        return np.where(minima_mask)

    def streamlines(self, start_points, n_steps=100):
        """Trace price flow from start points."""
        gx, gy = self.gradient()

        trajectories = []
        for start in start_points:
            x, y = start
            trajectory = [(x, y)]

            for _ in range(n_steps):
                # Follow negative gradient (towards lower prices)
                dx = -gx[int(y), int(x)]
                dy = -gy[int(y), int(x)]

                x += dx * 0.5
                y += dy * 0.5

                # Boundary check
                if not (0 <= x < gx.shape[1] and 0 <= y < gx.shape[0]):
                    break

                trajectory.append((x, y))

            trajectories.append(trajectory)

        return trajectories
```

## Fluid Dynamics Analogies

### Price Flow
```python
def price_flow_velocity(price_surface, viscosity=0.1):
    """
    Model price changes as fluid flow.

    High viscosity = sticky prices (slow adjustment)
    Low viscosity = liquid market (fast adjustment)
    """
    # Pressure gradient (price gradient)
    grad_y, grad_x = np.gradient(price_surface)

    # Velocity proportional to pressure gradient, inversely to viscosity
    velocity_x = -grad_x / viscosity
    velocity_y = -grad_y / viscosity

    return velocity_x, velocity_y


def market_turbulence(price_history, window=30):
    """
    Measure market turbulence (volatility analogous to Reynolds number).

    High turbulence = unpredictable, volatile market
    Low turbulence = smooth, predictable trends
    """
    returns = np.diff(price_history) / price_history[:-1]
    volatility = pd.Series(returns).rolling(window).std()

    return volatility
```

## Electromagnetic Field Analogy

### Amenity Field Effects
```python
def amenity_field(amenity_locations, amenity_strengths, grid_coords):
    """
    Model amenities as electric charges creating a field.

    Positive charges (amenities) increase prices nearby.
    Field strength decreases with distance (inverse square).
    """
    field = np.zeros(len(grid_coords))

    for location, strength in zip(amenity_locations, amenity_strengths):
        distances = np.sqrt(
            (grid_coords[:, 0] - location[0]) ** 2 +
            (grid_coords[:, 1] - location[1]) ** 2
        )

        # Inverse square law (with minimum distance to avoid singularity)
        field += strength / (distances ** 2 + 0.01)

    return field


def superposition_price_model(base_price, amenity_field, disamenity_field):
    """
    Total price = base + positive amenities - negative disamenities

    Like electric potential from multiple charges.
    """
    return base_price + amenity_field - disamenity_field
```

## Applications to Property

### MRT Station Impact Modeling
```python
def mrt_impact_physics(station_coords, grid_coords, impact_strength=10.0):
    """
    Model MRT impact using multiple physics concepts.
    """
    # Initial shock (wave)
    shock_amplitude, arrival_time = price_shock_propagation(
        station_coords, grid_coords, shock_magnitude=impact_strength
    )

    # Long-term equilibrium (diffusion)
    distances = np.sqrt(np.sum((grid_coords - station_coords) ** 2, axis=1))
    equilibrium = impact_strength * np.exp(-distances / 0.5)  # 500m decay

    return {
        "immediate_shock": shock_amplitude,
        "propagation_time": arrival_time,
        "long_term_impact": equilibrium
    }
```

## Common Pitfalls

1. **Over-interpretation**: Physics analogies are models, not laws
2. **Parameter Tuning**: Diffusion coefficients need calibration
3. **Boundary Conditions**: Real markets have boundaries
4. **Non-stationarity**: Parameters may change over time
5. **Validation**: Always validate against actual data

## Related Topics

- `../advanced-ml/spatial-statistics.md` - Geostatistical methods
- `network-science.md` - Graph-based spatial models
- `complexity-theory.md` - Phase transitions in markets
