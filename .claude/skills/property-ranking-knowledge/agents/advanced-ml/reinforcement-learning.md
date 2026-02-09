# Reinforcement Learning

Adaptive strategies for property bidding and negotiation.

## Why RL for Property

### Dynamic Decision Making
Property transactions involve sequential decisions under uncertainty:
- When to bid?
- How much to offer?
- When to walk away?
- When to reduce asking price?

### RL Advantages
- Learns optimal policies from interaction
- Adapts to changing market conditions
- Handles long-term consequences
- Balances exploration vs exploitation

## Core Concepts

### MDP Framework
```python
# State: Market conditions, property features, negotiation history
# Action: Bid amount, wait, walk away
# Reward: Profit from transaction (or negative if overpaid)
# Transition: Next state given action

class PropertyBiddingMDP:
    def __init__(self):
        self.state_dim = 10  # Market features
        self.action_space = ["wait", "bid_low", "bid_mid", "bid_high", "walk_away"]

    def get_state(self, listing, market, history):
        """Encode current state as vector."""
        return np.array([
            listing["price_diff_pct"],      # Overpriced amount
            listing["days_on_market"],      # Time pressure on seller
            listing["n_price_reductions"],  # Seller flexibility
            market["inventory_level"],      # Supply
            market["demand_index"],         # Demand
            market["price_trend"],          # Direction
            history["n_previous_bids"],     # Negotiation stage
            history["last_bid_response"],   # Seller's reaction
            history["time_since_last_bid"], # Urgency
            listing["quality_score"]        # Property desirability
        ])

    def take_action(self, state, action):
        """Simulate action and return (next_state, reward, done)."""
        # Simplified model of seller behavior
        pass
```

### Value Functions
```python
# State-value function: V(s) = E[Σ γᵗ rₜ | s₀ = s]
# Expected return starting from state s

# Action-value function: Q(s, a) = E[Σ γᵗ rₜ | s₀ = s, a₀ = a]
# Expected return taking action a in state s

# Bellman equation:
# Q(s, a) = r(s, a) + γ Σ P(s'|s,a) max_a' Q(s', a')
```

## Q-Learning

### Tabular Q-Learning
```python
import numpy as np
from collections import defaultdict

class QLearningAgent:
    """Basic Q-learning for discrete states/actions."""

    def __init__(self, n_actions, learning_rate=0.1, gamma=0.99, epsilon=0.1):
        self.n_actions = n_actions
        self.lr = learning_rate
        self.gamma = gamma
        self.epsilon = epsilon
        self.q_table = defaultdict(lambda: np.zeros(n_actions))

    def discretize_state(self, state):
        """Convert continuous state to discrete."""
        # Bin each dimension
        bins = [5, 5, 3, 5, 5, 3, 5, 3, 5, 5]  # Bins per dimension
        discrete = tuple(
            min(int(s * b), b - 1)
            for s, b in zip(state, bins)
        )
        return discrete

    def choose_action(self, state, training=True):
        """Epsilon-greedy action selection."""
        state = self.discretize_state(state)

        if training and np.random.random() < self.epsilon:
            return np.random.randint(self.n_actions)

        return np.argmax(self.q_table[state])

    def update(self, state, action, reward, next_state, done):
        """Q-learning update rule."""
        state = self.discretize_state(state)
        next_state = self.discretize_state(next_state)

        # Q(s,a) += α[r + γ max Q(s',a') - Q(s,a)]
        current_q = self.q_table[state][action]

        if done:
            target = reward
        else:
            target = reward + self.gamma * np.max(self.q_table[next_state])

        self.q_table[state][action] += self.lr * (target - current_q)
```

### Deep Q-Network (DQN)
```python
import torch
import torch.nn as nn
import torch.optim as optim
from collections import deque
import random

class DQN(nn.Module):
    """Deep Q-Network for continuous states."""

    def __init__(self, state_dim, n_actions):
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(state_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 64),
            nn.ReLU(),
            nn.Linear(64, n_actions)
        )

    def forward(self, x):
        return self.network(x)


class DQNAgent:
    """DQN with experience replay and target network."""

    def __init__(self, state_dim, n_actions, lr=1e-3, gamma=0.99):
        self.n_actions = n_actions
        self.gamma = gamma
        self.epsilon = 1.0
        self.epsilon_min = 0.01
        self.epsilon_decay = 0.995

        self.q_network = DQN(state_dim, n_actions)
        self.target_network = DQN(state_dim, n_actions)
        self.target_network.load_state_dict(self.q_network.state_dict())

        self.optimizer = optim.Adam(self.q_network.parameters(), lr=lr)
        self.memory = deque(maxlen=10000)

    def choose_action(self, state, training=True):
        if training and random.random() < self.epsilon:
            return random.randint(0, self.n_actions - 1)

        with torch.no_grad():
            state_tensor = torch.FloatTensor(state).unsqueeze(0)
            q_values = self.q_network(state_tensor)
            return q_values.argmax().item()

    def remember(self, state, action, reward, next_state, done):
        self.memory.append((state, action, reward, next_state, done))

    def replay(self, batch_size=32):
        if len(self.memory) < batch_size:
            return

        batch = random.sample(self.memory, batch_size)
        states, actions, rewards, next_states, dones = zip(*batch)

        states = torch.FloatTensor(states)
        actions = torch.LongTensor(actions)
        rewards = torch.FloatTensor(rewards)
        next_states = torch.FloatTensor(next_states)
        dones = torch.FloatTensor(dones)

        # Current Q values
        current_q = self.q_network(states).gather(1, actions.unsqueeze(1))

        # Target Q values
        with torch.no_grad():
            next_q = self.target_network(next_states).max(1)[0]
            target_q = rewards + (1 - dones) * self.gamma * next_q

        # Loss and update
        loss = nn.MSELoss()(current_q.squeeze(), target_q)
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()

        # Decay epsilon
        if self.epsilon > self.epsilon_min:
            self.epsilon *= self.epsilon_decay

    def update_target_network(self):
        self.target_network.load_state_dict(self.q_network.state_dict())
```

## Policy Gradient Methods

### REINFORCE
```python
class PolicyNetwork(nn.Module):
    """Policy network for action probabilities."""

    def __init__(self, state_dim, n_actions):
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(state_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 64),
            nn.ReLU(),
            nn.Linear(64, n_actions),
            nn.Softmax(dim=-1)
        )

    def forward(self, x):
        return self.network(x)


class REINFORCEAgent:
    """REINFORCE policy gradient algorithm."""

    def __init__(self, state_dim, n_actions, lr=1e-3, gamma=0.99):
        self.policy = PolicyNetwork(state_dim, n_actions)
        self.optimizer = optim.Adam(self.policy.parameters(), lr=lr)
        self.gamma = gamma
        self.episode_log_probs = []
        self.episode_rewards = []

    def choose_action(self, state):
        state_tensor = torch.FloatTensor(state).unsqueeze(0)
        probs = self.policy(state_tensor)

        # Sample action from distribution
        dist = torch.distributions.Categorical(probs)
        action = dist.sample()

        self.episode_log_probs.append(dist.log_prob(action))

        return action.item()

    def store_reward(self, reward):
        self.episode_rewards.append(reward)

    def update(self):
        """Update policy at end of episode."""
        # Calculate discounted returns
        returns = []
        G = 0
        for r in reversed(self.episode_rewards):
            G = r + self.gamma * G
            returns.insert(0, G)

        returns = torch.FloatTensor(returns)
        returns = (returns - returns.mean()) / (returns.std() + 1e-8)

        # Policy gradient loss
        loss = 0
        for log_prob, G in zip(self.episode_log_probs, returns):
            loss -= log_prob * G

        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()

        # Clear episode data
        self.episode_log_probs = []
        self.episode_rewards = []
```

## Property Bidding Environment

### Simulation Environment
```python
class PropertyBiddingEnv:
    """Simulated environment for property bidding."""

    def __init__(self, historical_data):
        self.data = historical_data
        self.reset()

    def reset(self):
        """Start new episode with random property."""
        self.current_property = self.data.sample(1).iloc[0]
        self.market_price = self.current_property["predicted_price"]
        self.asking_price = self.current_property["asking_price"]
        self.days_elapsed = 0
        self.bids_made = []
        self.done = False

        return self._get_state()

    def _get_state(self):
        """Current state vector."""
        return np.array([
            (self.asking_price - self.market_price) / self.market_price,
            self.days_elapsed / 180,
            len(self.bids_made) / 5,
            self.current_property["building_age"] / 50,
            self.current_property["area_ping"] / 50,
        ])

    def step(self, action):
        """Take action and return (state, reward, done, info)."""
        if action == 0:  # Wait
            self.days_elapsed += 7
            reward = -0.01  # Small penalty for waiting

            # Seller might reduce price
            if np.random.random() < 0.1:
                self.asking_price *= 0.98

        elif action in [1, 2, 3]:  # Bid (low, mid, high)
            bid_fractions = {1: 0.85, 2: 0.92, 3: 0.98}
            bid = self.asking_price * bid_fractions[action]
            self.bids_made.append(bid)

            # Seller acceptance probability
            discount = (self.asking_price - bid) / self.asking_price
            accept_prob = self._acceptance_probability(discount)

            if np.random.random() < accept_prob:
                # Bid accepted!
                profit = (self.market_price - bid) / self.market_price
                reward = profit * 10  # Scale reward
                self.done = True
            else:
                reward = -0.02  # Penalty for rejected bid
                self.days_elapsed += 3

        elif action == 4:  # Walk away
            reward = 0
            self.done = True

        # Timeout
        if self.days_elapsed > 180:
            reward = -0.5  # Penalty for taking too long
            self.done = True

        return self._get_state(), reward, self.done, {}

    def _acceptance_probability(self, discount):
        """Model seller's acceptance based on discount."""
        # Higher discount = lower acceptance
        # Longer on market = higher acceptance
        base_prob = 0.5
        discount_effect = -discount * 5
        time_effect = self.days_elapsed / 180 * 0.3

        return np.clip(base_prob + discount_effect + time_effect, 0.05, 0.95)
```

### Training Loop
```python
def train_bidding_agent(env, agent, n_episodes=1000):
    """Train RL agent on bidding environment."""
    rewards_history = []

    for episode in range(n_episodes):
        state = env.reset()
        episode_reward = 0

        while True:
            action = agent.choose_action(state, training=True)
            next_state, reward, done, _ = env.step(action)

            agent.remember(state, action, reward, next_state, done)
            agent.replay()

            episode_reward += reward
            state = next_state

            if done:
                break

        rewards_history.append(episode_reward)

        # Update target network periodically
        if episode % 10 == 0:
            agent.update_target_network()

        if episode % 100 == 0:
            avg_reward = np.mean(rewards_history[-100:])
            print(f"Episode {episode}, Avg Reward: {avg_reward:.3f}")

    return rewards_history
```

## Multi-Agent Systems

### Buyer-Seller Negotiation
```python
class NegotiationGame:
    """Multi-agent negotiation between buyer and seller."""

    def __init__(self, property_value):
        self.true_value = property_value
        self.buyer_reserve = property_value * np.random.uniform(0.9, 1.1)
        self.seller_reserve = property_value * np.random.uniform(0.85, 1.05)

    def simulate_negotiation(self, buyer_agent, seller_agent, max_rounds=10):
        """Simulate negotiation between two agents."""
        buyer_offer = None
        seller_ask = self.true_value * 1.15  # Initial ask

        for round in range(max_rounds):
            # Buyer makes offer
            buyer_state = self._get_buyer_state(buyer_offer, seller_ask, round)
            buyer_action = buyer_agent.choose_action(buyer_state)
            buyer_offer = self._action_to_offer(buyer_action, seller_ask)

            # Check if seller accepts
            if buyer_offer >= self.seller_reserve:
                return {"deal": True, "price": buyer_offer, "rounds": round + 1}

            # Seller counters
            seller_state = self._get_seller_state(buyer_offer, seller_ask, round)
            seller_action = seller_agent.choose_action(seller_state)
            seller_ask = self._action_to_ask(seller_action, buyer_offer)

            # Check if buyer accepts
            if seller_ask <= self.buyer_reserve:
                return {"deal": True, "price": seller_ask, "rounds": round + 1}

        return {"deal": False, "price": None, "rounds": max_rounds}
```

## Common Pitfalls

1. **Simulation Bias**: Environment must match reality
2. **Sparse Rewards**: Transactions are infrequent
3. **Non-stationarity**: Market conditions change
4. **Sample Efficiency**: Limited real data
5. **Exploration Cost**: Can't experiment with real money

## Related Topics

- `../ml-statistics/bayesian-statistics.md` - Thompson sampling exploration
- `../cross-disciplinary/game-theory.md` - Multi-agent strategies
- `../cross-disciplinary/behavioral-economics.md` - Modeling counterparty
