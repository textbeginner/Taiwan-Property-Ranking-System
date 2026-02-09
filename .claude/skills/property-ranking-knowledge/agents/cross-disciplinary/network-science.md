# Network Science

Graph-based approaches for modeling property market dynamics.

## Why Networks for Property

### Properties as Nodes
- Each property is a node
- Connections represent relationships
- Network structure reveals market dynamics

### Relationship Types
1. **Spatial proximity**: Properties near each other
2. **Transaction flow**: Buyer/seller connections
3. **Feature similarity**: Similar properties
4. **Price influence**: Price transmission paths

## Graph Construction

### Spatial Proximity Network
```python
import networkx as nx
import numpy as np
from scipy.spatial import KDTree

def build_spatial_network(properties, radius_km=0.5):
    """
    Build network where nearby properties are connected.
    """
    G = nx.Graph()

    # Add nodes with attributes
    for idx, prop in properties.iterrows():
        G.add_node(
            idx,
            lat=prop["lat"],
            lon=prop["lon"],
            price=prop["price_per_ping"],
            area=prop["area_ping"]
        )

    # Build KD-tree for efficient neighbor search
    coords = properties[["lat", "lon"]].values
    tree = KDTree(coords)

    # Connect nearby properties
    for i, coord in enumerate(coords):
        # Find neighbors within radius (approximate km to degree)
        indices = tree.query_ball_point(coord, r=radius_km / 111)

        for j in indices:
            if i < j:  # Avoid duplicates
                dist = haversine_distance(coords[i], coords[j])
                G.add_edge(i, j, weight=1/dist, distance=dist)

    return G


def build_knn_network(properties, k=5):
    """
    Build k-nearest neighbor network.
    """
    G = nx.DiGraph()  # Directed for asymmetric relationships

    coords = properties[["lat", "lon"]].values
    tree = KDTree(coords)

    for i, coord in enumerate(coords):
        distances, indices = tree.query(coord, k=k+1)

        for j, dist in zip(indices[1:], distances[1:]):  # Skip self
            G.add_edge(i, j, weight=1/dist, distance=dist)

    return G
```

### Similarity Network
```python
from sklearn.metrics.pairwise import cosine_similarity

def build_similarity_network(properties, threshold=0.8):
    """
    Connect properties with similar features.
    """
    G = nx.Graph()

    # Feature vector
    features = properties[[
        "area_ping", "building_age", "floor", "total_floors"
    ]].values

    # Normalize
    features = (features - features.mean(axis=0)) / features.std(axis=0)

    # Compute similarity
    sim_matrix = cosine_similarity(features)

    # Add edges for high similarity
    n = len(properties)
    for i in range(n):
        for j in range(i + 1, n):
            if sim_matrix[i, j] > threshold:
                G.add_edge(i, j, weight=sim_matrix[i, j])

    return G
```

## Network Metrics

### Centrality Measures
```python
def compute_centralities(G):
    """
    Compute various centrality measures.
    """
    return {
        # Degree centrality: well-connected properties
        "degree": nx.degree_centrality(G),

        # Betweenness: properties on important paths
        "betweenness": nx.betweenness_centrality(G, weight="weight"),

        # Closeness: properties close to all others
        "closeness": nx.closeness_centrality(G, distance="distance"),

        # Eigenvector: connected to important neighbors
        "eigenvector": nx.eigenvector_centrality_numpy(G, weight="weight"),

        # PageRank: importance accounting for neighbor importance
        "pagerank": nx.pagerank(G, weight="weight")
    }


def identify_price_leaders(G, properties):
    """
    Find properties that lead price trends (high influence).
    """
    centralities = compute_centralities(G)

    # Combine centrality with price information
    scores = []
    for node in G.nodes():
        score = (
            0.3 * centralities["eigenvector"][node] +
            0.3 * centralities["betweenness"][node] +
            0.4 * centralities["pagerank"][node]
        )
        scores.append((node, score))

    # Top influencers
    leaders = sorted(scores, key=lambda x: x[1], reverse=True)[:10]

    return leaders
```

### Community Detection
```python
from networkx.algorithms import community

def detect_market_segments(G, method="louvain"):
    """
    Detect communities (market segments) in property network.
    """
    if method == "louvain":
        communities = community.louvain_communities(G, weight="weight")
    elif method == "girvan_newman":
        comp = community.girvan_newman(G)
        communities = next(comp)
    elif method == "label_propagation":
        communities = list(community.label_propagation_communities(G))

    # Assign community labels
    community_map = {}
    for i, comm in enumerate(communities):
        for node in comm:
            community_map[node] = i

    return community_map, communities


def analyze_community_prices(G, communities, properties):
    """
    Analyze price patterns within detected communities.
    """
    results = []

    for i, comm in enumerate(communities):
        comm_prices = [G.nodes[n]["price"] for n in comm]

        results.append({
            "community": i,
            "size": len(comm),
            "mean_price": np.mean(comm_prices),
            "std_price": np.std(comm_prices),
            "price_range": (min(comm_prices), max(comm_prices))
        })

    return results
```

## Price Diffusion on Networks

### Label Propagation for Price Estimation
```python
def network_price_propagation(G, known_nodes, known_prices, n_iterations=100):
    """
    Estimate prices for unknown nodes via label propagation.
    """
    # Initialize prices
    prices = {}
    for node in G.nodes():
        if node in known_nodes:
            prices[node] = known_prices[known_nodes.index(node)]
        else:
            # Initialize with neighbor average or global mean
            neighbors = list(G.neighbors(node))
            known_neighbors = [n for n in neighbors if n in known_nodes]
            if known_neighbors:
                prices[node] = np.mean([
                    known_prices[known_nodes.index(n)]
                    for n in known_neighbors
                ])
            else:
                prices[node] = np.mean(known_prices)

    # Iterate
    for _ in range(n_iterations):
        new_prices = prices.copy()

        for node in G.nodes():
            if node not in known_nodes:
                # Weighted average of neighbors
                neighbors = list(G.neighbors(node))
                if neighbors:
                    weights = [G[node][n].get("weight", 1) for n in neighbors]
                    neighbor_prices = [prices[n] for n in neighbors]
                    new_prices[node] = np.average(neighbor_prices, weights=weights)

        prices = new_prices

    return prices
```

### Graph Neural Networks
```python
import torch
import torch.nn as nn
from torch_geometric.nn import GCNConv, GATConv

class PropertyGNN(nn.Module):
    """
    Graph Neural Network for property price prediction.
    """

    def __init__(self, in_features, hidden_dim=64):
        super().__init__()
        self.conv1 = GCNConv(in_features, hidden_dim)
        self.conv2 = GCNConv(hidden_dim, hidden_dim)
        self.conv3 = GCNConv(hidden_dim, hidden_dim)
        self.fc = nn.Linear(hidden_dim, 1)

    def forward(self, x, edge_index, edge_weight=None):
        # Message passing layers
        x = torch.relu(self.conv1(x, edge_index, edge_weight))
        x = torch.relu(self.conv2(x, edge_index, edge_weight))
        x = torch.relu(self.conv3(x, edge_index, edge_weight))

        # Prediction
        return self.fc(x)


class AttentionGNN(nn.Module):
    """
    Graph Attention Network - learns importance of neighbors.
    """

    def __init__(self, in_features, hidden_dim=64, heads=4):
        super().__init__()
        self.conv1 = GATConv(in_features, hidden_dim, heads=heads)
        self.conv2 = GATConv(hidden_dim * heads, hidden_dim, heads=1)
        self.fc = nn.Linear(hidden_dim, 1)

    def forward(self, x, edge_index):
        x = torch.relu(self.conv1(x, edge_index))
        x = torch.relu(self.conv2(x, edge_index))
        return self.fc(x)
```

## Influence and Contagion

### Price Cascade Model
```python
def simulate_price_cascade(G, initial_shock_nodes, shock_magnitude=0.1,
                            threshold=0.05):
    """
    Simulate how price changes cascade through network.

    Similar to epidemic spreading models.
    """
    # Initialize states
    affected = set(initial_shock_nodes)
    price_changes = {n: shock_magnitude for n in initial_shock_nodes}

    # Cascade simulation
    history = [affected.copy()]

    while True:
        new_affected = set()

        for node in affected:
            for neighbor in G.neighbors(node):
                if neighbor not in affected:
                    # Check if influence exceeds threshold
                    edge_weight = G[node][neighbor].get("weight", 1)
                    influence = price_changes[node] * edge_weight

                    if influence > threshold:
                        new_affected.add(neighbor)
                        price_changes[neighbor] = influence * 0.8  # Decay

        if not new_affected:
            break

        affected.update(new_affected)
        history.append(affected.copy())

    return history, price_changes
```

### Influence Maximization
```python
def find_influential_properties(G, k=10, method="greedy"):
    """
    Find k properties that maximize influence spread.

    Useful for identifying market-moving properties.
    """
    if method == "greedy":
        selected = []
        remaining = set(G.nodes())

        for _ in range(k):
            best_node = None
            best_spread = 0

            for node in remaining:
                # Simulate spread with this node
                spread = len(simulate_price_cascade(
                    G, selected + [node], threshold=0.05
                )[0][-1])

                if spread > best_spread:
                    best_spread = spread
                    best_node = node

            selected.append(best_node)
            remaining.remove(best_node)

        return selected

    elif method == "pagerank":
        pr = nx.pagerank(G, weight="weight")
        return sorted(pr, key=pr.get, reverse=True)[:k]
```

## Temporal Network Analysis

### Dynamic Network Construction
```python
def build_temporal_network(transactions, time_window_days=90):
    """
    Build network that evolves over time.
    """
    from datetime import timedelta

    # Sort by date
    transactions = transactions.sort_values("transaction_date")

    snapshots = []
    start_date = transactions["transaction_date"].min()
    end_date = transactions["transaction_date"].max()

    current_date = start_date
    while current_date < end_date:
        window_end = current_date + timedelta(days=time_window_days)

        # Transactions in this window
        mask = (
            (transactions["transaction_date"] >= current_date) &
            (transactions["transaction_date"] < window_end)
        )
        window_data = transactions[mask]

        # Build network for this window
        G = build_spatial_network(window_data)
        snapshots.append((current_date, G))

        current_date += timedelta(days=30)  # Monthly snapshots

    return snapshots


def network_evolution_metrics(snapshots):
    """
    Track how network metrics evolve over time.
    """
    metrics = []

    for date, G in snapshots:
        metrics.append({
            "date": date,
            "n_nodes": G.number_of_nodes(),
            "n_edges": G.number_of_edges(),
            "density": nx.density(G),
            "clustering": nx.average_clustering(G),
            "n_components": nx.number_connected_components(G)
        })

    return pd.DataFrame(metrics)
```

## Common Pitfalls

1. **Edge Definition**: Arbitrary thresholds for connections
2. **Scale Dependence**: Results depend on network resolution
3. **Sparsity**: Property networks may be too sparse
4. **Directionality**: Price influence may be directional
5. **Temporal Dynamics**: Static networks miss time evolution

## Related Topics

- `physics-spatial-methods.md` - Continuous spatial models
- `complexity-theory.md` - Emergent network properties
- `../advanced-ml/spatial-statistics.md` - Geostatistical methods
