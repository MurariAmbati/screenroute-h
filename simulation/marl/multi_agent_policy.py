# made by murari ambati
"""
ScreenRoute — Multi-Agent Reinforcement Learning for Screening Policy
======================================================================

Models the screening decision process as a cooperative multi-agent system
where each agent type represents a different stakeholder:

  • Patient Agent — maximises health outcomes, minimises burden
  • Radiologist Agent — manages workload, detection accuracy
  • Health System Agent — optimises population coverage under budget
  • Policy Maker Agent — balances equity across subpopulations

Uses QMIX (monotonic value decomposition) for decentralised execution with
centralised training, enabling each agent to act on local observations
while the joint policy optimises global screening outcomes.

Reference: Rashid et al. "QMIX: Monotonic Value Function Factorisation"
  (ICML 2018) — adapted for healthcare screening coordination.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np


# ---------------------------------------------------------------------------
# Agent Types and Actions
# ---------------------------------------------------------------------------

class AgentType(Enum):
    PATIENT = "patient"
    RADIOLOGIST = "radiologist"
    HEALTH_SYSTEM = "health_system"
    POLICY_MAKER = "policy_maker"


class ScreeningAction(Enum):
    NO_SCREEN = 0
    MAMMOGRAPHY = 1
    TOMOSYNTHESIS = 2
    MRI = 3
    ULTRASOUND = 4
    COMBINED = 5
    DEFER = 6


@dataclass
class AgentObservation:
    agent_type: AgentType
    local_features: np.ndarray
    communication: Optional[np.ndarray] = None


@dataclass
class EnvironmentState:
    """Full state of the screening environment."""
    patient_features: np.ndarray   # [N_patients, D]
    system_budget: float
    radiologist_workload: float
    equity_scores: np.ndarray      # [N_subgroups]
    time_step: int
    detection_history: List[bool] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Individual Agent Network (DRQN — Deep Recurrent Q-Network)
# ---------------------------------------------------------------------------

class AgentNetwork(nn.Module):
    """
    Individual agent's Q-network with GRU for partial observability.
    Each agent observes only its local features + communication messages.
    """

    def __init__(
        self,
        obs_dim: int,
        n_actions: int = 7,
        hidden_dim: int = 64,
        comm_dim: int = 16,
    ) -> None:
        super().__init__()
        self.obs_encoder = nn.Sequential(
            nn.Linear(obs_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
        )
        self.gru = nn.GRUCell(hidden_dim + comm_dim, hidden_dim)
        self.q_head = nn.Linear(hidden_dim, n_actions)
        self.comm_head = nn.Linear(hidden_dim, comm_dim)
        self.hidden_dim = hidden_dim
        self.n_actions = n_actions

    def forward(
        self,
        obs: torch.Tensor,           # [B, obs_dim]
        hidden: torch.Tensor,         # [B, hidden_dim]
        comm_in: Optional[torch.Tensor] = None,  # [B, comm_dim]
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Returns (q_values, new_hidden, comm_out)."""
        h = self.obs_encoder(obs)

        if comm_in is None:
            comm_in = torch.zeros(obs.shape[0], self.comm_head.out_features, device=obs.device)

        gru_input = torch.cat([h, comm_in], dim=-1)
        new_hidden = self.gru(gru_input, hidden)

        q_values = self.q_head(new_hidden)
        comm_out = self.comm_head(new_hidden)

        return q_values, new_hidden, comm_out


# ---------------------------------------------------------------------------
# QMIX Mixing Network
# ---------------------------------------------------------------------------

class QMIXMixer(nn.Module):
    """
    QMIX mixing network — combines individual agent Q-values into
    Q_total using a monotonic mixing function conditioned on global state.

    Guarantees: argmax Q_total = argmax Q_i for each agent (decentralisable).
    """

    def __init__(
        self,
        n_agents: int,
        state_dim: int,
        mixing_dim: int = 32,
    ) -> None:
        super().__init__()
        self.n_agents = n_agents

        # Hypernetworks generate mixing weights from global state
        self.hyper_w1 = nn.Sequential(
            nn.Linear(state_dim, mixing_dim),
            nn.ReLU(),
            nn.Linear(mixing_dim, n_agents * mixing_dim),
        )
        self.hyper_b1 = nn.Linear(state_dim, mixing_dim)

        self.hyper_w2 = nn.Sequential(
            nn.Linear(state_dim, mixing_dim),
            nn.ReLU(),
            nn.Linear(mixing_dim, mixing_dim),
        )
        self.hyper_b2 = nn.Sequential(
            nn.Linear(state_dim, mixing_dim),
            nn.ReLU(),
            nn.Linear(mixing_dim, 1),
        )
        self.mixing_dim = mixing_dim

    def forward(
        self,
        agent_qs: torch.Tensor,  # [B, n_agents]
        state: torch.Tensor,     # [B, state_dim]
    ) -> torch.Tensor:
        B = agent_qs.shape[0]

        # First layer weights (positive via abs to ensure monotonicity)
        w1 = self.hyper_w1(state).abs().view(B, self.n_agents, self.mixing_dim)
        b1 = self.hyper_b1(state).view(B, 1, self.mixing_dim)

        # [B, 1, n_agents] x [B, n_agents, mixing_dim] → [B, 1, mixing_dim]
        h = F.elu(torch.bmm(agent_qs.unsqueeze(1), w1) + b1)

        # Second layer
        w2 = self.hyper_w2(state).abs().view(B, self.mixing_dim, 1)
        b2 = self.hyper_b2(state).view(B, 1, 1)

        q_total = torch.bmm(h, w2) + b2
        return q_total.squeeze(-1).squeeze(-1)  # [B]


# ---------------------------------------------------------------------------
# Communication Protocol
# ---------------------------------------------------------------------------

class CommunicationProtocol:
    """
    Learned communication between agents.
    Each agent broadcasts a message; messages are aggregated per-type.
    """

    def __init__(self, n_agents: int, comm_dim: int = 16) -> None:
        self.n_agents = n_agents
        self.comm_dim = comm_dim

    def aggregate(
        self,
        messages: List[torch.Tensor],  # list of [B, comm_dim] per agent
        agent_types: List[AgentType],
    ) -> List[torch.Tensor]:
        """Each agent receives mean of other agents' messages."""
        all_msgs = torch.stack(messages, dim=1)  # [B, n_agents, comm_dim]
        total = all_msgs.sum(dim=1, keepdim=True)  # [B, 1, comm_dim]

        aggregated = []
        for i in range(self.n_agents):
            # Mean of all OTHER agents' messages
            other_sum = total.squeeze(1) - messages[i]
            other_mean = other_sum / max(self.n_agents - 1, 1)
            aggregated.append(other_mean)

        return aggregated


# ---------------------------------------------------------------------------
# Reward Decomposition
# ---------------------------------------------------------------------------

class ScreeningRewardFunction:
    """
    Multi-objective reward function for screening policy.
    Balances detection, cost, equity, and patient burden.
    """

    def __init__(
        self,
        detection_weight: float = 10.0,
        cost_weight: float = -0.1,
        equity_weight: float = 2.0,
        burden_weight: float = -0.5,
        false_positive_penalty: float = -3.0,
    ) -> None:
        self.detection_weight = detection_weight
        self.cost_weight = cost_weight
        self.equity_weight = equity_weight
        self.burden_weight = burden_weight
        self.false_positive_penalty = false_positive_penalty

    def compute(
        self,
        detected_cancers: int,
        false_positives: int,
        total_cost: float,
        equity_variance: float,
        patient_burden_score: float,
    ) -> Dict[str, float]:
        r_detection = self.detection_weight * detected_cancers
        r_false_pos = self.false_positive_penalty * false_positives
        r_cost = self.cost_weight * total_cost
        r_equity = self.equity_weight * (1.0 / (1.0 + equity_variance))
        r_burden = self.burden_weight * patient_burden_score

        total = r_detection + r_false_pos + r_cost + r_equity + r_burden

        return {
            "total": total,
            "detection": r_detection,
            "false_positive": r_false_pos,
            "cost": r_cost,
            "equity": r_equity,
            "burden": r_burden,
        }


# ---------------------------------------------------------------------------
# Replay Buffer
# ---------------------------------------------------------------------------

@dataclass
class Transition:
    observations: List[np.ndarray]  # per agent
    actions: List[int]
    reward: float
    next_observations: List[np.ndarray]
    global_state: np.ndarray
    next_global_state: np.ndarray
    done: bool


class ReplayBuffer:
    def __init__(self, capacity: int = 50_000) -> None:
        self._buffer: List[Transition] = []
        self._capacity = capacity
        self._pos = 0

    def push(self, transition: Transition) -> None:
        if len(self._buffer) < self._capacity:
            self._buffer.append(transition)
        else:
            self._buffer[self._pos] = transition
        self._pos = (self._pos + 1) % self._capacity

    def sample(self, batch_size: int) -> List[Transition]:
        indices = np.random.choice(len(self._buffer), batch_size, replace=False)
        return [self._buffer[i] for i in indices]

    def __len__(self) -> int:
        return len(self._buffer)


# ---------------------------------------------------------------------------
# MARL Screening Controller
# ---------------------------------------------------------------------------

class MARLScreeningController:
    """
    Multi-Agent RL controller for cooperative screening policy optimisation.

    Manages 4 agent types that jointly decide screening actions:
      1. Patient Agent → accepts/defers screening
      2. Radiologist Agent → recommends modality, manages workload
      3. Health System Agent → allocates budget across facilities
      4. Policy Maker Agent → adjusts equity weights

    Training: Centralised (QMIX with global state)
    Execution: Decentralised (each agent uses local observation only)
    """

    def __init__(
        self,
        obs_dims: Optional[Dict[AgentType, int]] = None,
        n_actions: int = 7,
        hidden_dim: int = 64,
        state_dim: int = 128,
        comm_dim: int = 16,
        gamma: float = 0.99,
        lr: float = 3e-4,
        target_update_freq: int = 200,
    ) -> None:
        default_obs = {
            AgentType.PATIENT: 32,
            AgentType.RADIOLOGIST: 48,
            AgentType.HEALTH_SYSTEM: 24,
            AgentType.POLICY_MAKER: 20,
        }
        obs_dims = obs_dims or default_obs
        self.agent_types = list(obs_dims.keys())
        n_agents = len(self.agent_types)

        # Agent networks
        self.agents: Dict[AgentType, AgentNetwork] = {}
        self.target_agents: Dict[AgentType, AgentNetwork] = {}
        for atype in self.agent_types:
            net = AgentNetwork(obs_dims[atype], n_actions, hidden_dim, comm_dim)
            target_net = AgentNetwork(obs_dims[atype], n_actions, hidden_dim, comm_dim)
            target_net.load_state_dict(net.state_dict())
            self.agents[atype] = net
            self.target_agents[atype] = target_net

        # QMIX mixer
        self.mixer = QMIXMixer(n_agents, state_dim)
        self.target_mixer = QMIXMixer(n_agents, state_dim)
        self.target_mixer.load_state_dict(self.mixer.state_dict())

        # Communication
        self.comm = CommunicationProtocol(n_agents, comm_dim)

        # Reward function
        self.reward_fn = ScreeningRewardFunction()

        # Replay buffer
        self.buffer = ReplayBuffer()

        # Optimiser
        all_params = list(self.mixer.parameters())
        for net in self.agents.values():
            all_params.extend(net.parameters())
        self.optimizer = torch.optim.Adam(all_params, lr=lr)

        self.gamma = gamma
        self.n_actions = n_actions
        self.hidden_dim = hidden_dim
        self.target_update_freq = target_update_freq
        self._step_count = 0

    def select_actions(
        self,
        observations: Dict[AgentType, torch.Tensor],
        hiddens: Dict[AgentType, torch.Tensor],
        epsilon: float = 0.1,
    ) -> Tuple[Dict[AgentType, int], Dict[AgentType, torch.Tensor]]:
        """Epsilon-greedy action selection with inter-agent communication."""
        actions = {}
        new_hiddens = {}
        messages = []

        # First pass: compute Q-values and messages
        q_values_all = {}
        for atype in self.agent_types:
            obs = observations[atype]
            hidden = hiddens[atype]
            q, new_h, msg = self.agents[atype](obs, hidden)
            q_values_all[atype] = q
            new_hiddens[atype] = new_h
            messages.append(msg)

        # Communication round
        comm_msgs = self.comm.aggregate(messages, self.agent_types)

        # Second pass: refine with communication
        for i, atype in enumerate(self.agent_types):
            obs = observations[atype]
            q, new_h, _ = self.agents[atype](obs, new_hiddens[atype], comm_msgs[i])
            new_hiddens[atype] = new_h

            # Epsilon-greedy
            if np.random.random() < epsilon:
                actions[atype] = np.random.randint(self.n_actions)
            else:
                actions[atype] = q.argmax(dim=-1).item()

        return actions, new_hiddens

    def train_step(self, batch_size: int = 32) -> Optional[Dict[str, float]]:
        """One QMIX training step."""
        if len(self.buffer) < batch_size:
            return None

        batch = self.buffer.sample(batch_size)

        # Gather agent Q-values for chosen actions
        agent_qs = []
        target_agent_qs = []

        for i, atype in enumerate(self.agent_types):
            obs = torch.stack([
                torch.tensor(t.observations[i], dtype=torch.float32)
                for t in batch
            ])
            next_obs = torch.stack([
                torch.tensor(t.next_observations[i], dtype=torch.float32)
                for t in batch
            ])
            actions_taken = torch.tensor(
                [t.actions[i] for t in batch], dtype=torch.long
            )

            hidden = torch.zeros(batch_size, self.hidden_dim)
            q, _, _ = self.agents[atype](obs, hidden)
            q_taken = q.gather(1, actions_taken.unsqueeze(1)).squeeze(1)
            agent_qs.append(q_taken)

            # Target Q
            with torch.no_grad():
                tgt_q, _, _ = self.target_agents[atype](next_obs, hidden)
                target_agent_qs.append(tgt_q.max(dim=-1)[0])

        # Stack per-agent Qs
        agent_qs_stacked = torch.stack(agent_qs, dim=1)  # [B, n_agents]
        target_qs_stacked = torch.stack(target_agent_qs, dim=1)  # [B, n_agents]

        # Global state
        state = torch.stack([
            torch.tensor(t.global_state, dtype=torch.float32) for t in batch
        ])
        next_state = torch.stack([
            torch.tensor(t.next_global_state, dtype=torch.float32) for t in batch
        ])
        rewards = torch.tensor([t.reward for t in batch], dtype=torch.float32)
        dones = torch.tensor([t.done for t in batch], dtype=torch.float32)

        # QMIX
        q_total = self.mixer(agent_qs_stacked, state)
        with torch.no_grad():
            target_q_total = self.target_mixer(target_qs_stacked, next_state)
            target = rewards + self.gamma * (1 - dones) * target_q_total

        loss = F.mse_loss(q_total, target)

        self.optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(
            [p for net in self.agents.values() for p in net.parameters()]
            + list(self.mixer.parameters()),
            10.0,
        )
        self.optimizer.step()

        # Update targets
        self._step_count += 1
        if self._step_count % self.target_update_freq == 0:
            self._update_targets()

        return {"loss": loss.item(), "q_total_mean": q_total.mean().item()}

    def _update_targets(self) -> None:
        self.target_mixer.load_state_dict(self.mixer.state_dict())
        for atype in self.agent_types:
            self.target_agents[atype].load_state_dict(
                self.agents[atype].state_dict()
            )
