# made by murari ambati
"""Monte Carlo Tree Search (MCTS) planner for screening policy.

Uses the learned world model to simulate future screening trajectories
and select actions that optimize long-term benefit-harm trade-offs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import torch
import torch.nn as nn


@dataclass
class MCTSNode:
    """A node in the MCTS search tree."""
    state: torch.Tensor
    parent: MCTSNode | None = None
    action: int | None = None
    children: dict[int, MCTSNode] = field(default_factory=dict)
    visit_count: int = 0
    total_value: float = 0.0
    prior_prob: float = 0.0

    @property
    def q_value(self) -> float:
        """Average value of this node."""
        if self.visit_count == 0:
            return 0.0
        return self.total_value / self.visit_count

    def ucb_score(self, c_puct: float = 1.5) -> float:
        """Upper Confidence Bound score for tree policy."""
        if self.parent is None:
            return 0.0
        exploration = c_puct * self.prior_prob * math.sqrt(self.parent.visit_count) / (1 + self.visit_count)
        return self.q_value + exploration


class MCTSPlanner:
    """MCTS planner that uses the POMDP world model for rollouts.

    Planning loop:
    1. Selection: Traverse tree using UCB scores
    2. Expansion: Use policy network priors to create child nodes
    3. Simulation: Use world model to simulate future trajectory
    4. Backpropagation: Update node statistics

    This enables look-ahead planning for screening decisions,
    considering multi-step consequences of actions.
    """

    def __init__(
        self,
        world_model: nn.Module,
        policy_network: nn.Module,
        num_simulations: int = 200,
        c_puct: float = 1.5,
        discount: float = 0.99,
        max_depth: int = 10,
        action_dim: int = 150,
    ):
        self.world_model = world_model
        self.policy_network = policy_network
        self.num_simulations = num_simulations
        self.c_puct = c_puct
        self.discount = discount
        self.max_depth = max_depth
        self.action_dim = action_dim

    @torch.no_grad()
    def plan(self, root_state: torch.Tensor) -> dict[str, any]:
        """Run MCTS planning from the given state.

        Args:
            root_state: (1, state_dim) current patient state.

        Returns:
            Dict with:
            - action: selected action index
            - action_probs: visit-count distribution over actions
            - root_value: estimated value at root
            - tree_depth: maximum depth reached
        """
        root = MCTSNode(state=root_state)
        self._expand(root)

        for _ in range(self.num_simulations):
            node = self._select(root)
            value = self._simulate(node)
            self._backpropagate(node, value)

        # Select action based on visit counts
        visit_counts = torch.zeros(self.action_dim)
        for action, child in root.children.items():
            visit_counts[action] = child.visit_count

        action_probs = visit_counts / visit_counts.sum()
        selected_action = visit_counts.argmax().item()

        return {
            "action": selected_action,
            "action_probs": action_probs,
            "root_value": root.q_value,
            "tree_depth": self._max_depth(root),
        }

    def _select(self, node: MCTSNode) -> MCTSNode:
        """Select leaf node by traversing tree with UCB scores."""
        current = node
        depth = 0
        while current.children and depth < self.max_depth:
            best_score = -float("inf")
            best_child = None
            for child in current.children.values():
                score = child.ucb_score(self.c_puct)
                if score > best_score:
                    best_score = score
                    best_child = child
            if best_child is None:
                break
            current = best_child
            depth += 1
        return current

    def _expand(self, node: MCTSNode) -> None:
        """Expand a leaf node using the policy network as prior."""
        policy_out = self.policy_network(node.state)
        priors = policy_out["action_probs"].squeeze(0)

        # Only expand top-K actions to keep tree manageable
        top_k = min(20, self.action_dim)
        top_probs, top_actions = priors.topk(top_k)

        for prob, action in zip(top_probs, top_actions):
            action_idx = action.item()
            # Use world model to predict next state
            action_tensor = torch.zeros(1, self.action_dim, device=node.state.device)
            action_tensor[0, action_idx] = 1.0

            next_state = self.world_model.transition(node.state, action_tensor)
            child = MCTSNode(
                state=next_state,
                parent=node,
                action=action_idx,
                prior_prob=prob.item(),
            )
            node.children[action_idx] = child

    def _simulate(self, node: MCTSNode) -> float:
        """Simulate future trajectory from leaf node using world model."""
        state = node.state
        total_reward = 0.0
        discount = 1.0

        for _ in range(self.max_depth):
            # Use policy for action selection during simulation
            policy_out = self.policy_network(state)
            action_idx = policy_out["action_probs"].argmax(dim=-1).item()

            action_tensor = torch.zeros(1, self.action_dim, device=state.device)
            action_tensor[0, action_idx] = 1.0

            reward = self.world_model.reward(state, action_tensor)
            state = self.world_model.transition(state, action_tensor)

            total_reward += discount * reward.item()
            discount *= self.discount

        # Add terminal value estimate
        value = self.policy_network(state)["value"]
        total_reward += discount * value.item()

        return total_reward

    def _backpropagate(self, node: MCTSNode, value: float) -> None:
        """Backpropagate value up the tree."""
        current = node
        while current is not None:
            current.visit_count += 1
            current.total_value += value
            current = current.parent

    def _max_depth(self, node: MCTSNode) -> int:
        """Compute maximum depth of the tree."""
        if not node.children:
            return 0
        return 1 + max(self._max_depth(c) for c in node.children.values())
