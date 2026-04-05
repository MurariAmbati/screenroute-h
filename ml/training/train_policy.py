# made by murari ambati
"""Stage 4: Train screening policy (CPO actor-critic + MCTS planner)."""

from __future__ import annotations

import argparse
from pathlib import Path

import torch
from torch.utils.data import DataLoader

from screenroute.policy.policy_network import PolicyNetwork
from screenroute.policy.optimizer import CPOOptimizer
from screenroute.policy.reward_model import RewardModel
from screenroute.policy.constraints import ConstraintChecker
from screenroute.policy.trajectory_buffer import TrajectoryBuffer, Trajectory
from screenroute.policy.mcts_planner import MCTSPlanner
from screenroute.world_model.screening_world_model import ScreeningWorldModel
from screenroute.utils.reproducibility import set_seed, get_device
from screenroute.utils.checkpointing import BestModelTracker


def collect_trajectories(
    policy: PolicyNetwork,
    world_model: ScreeningWorldModel,
    buffer: TrajectoryBuffer,
    num_trajectories: int,
    device: torch.device,
    max_horizon: int = 30,
) -> None:
    """Collect trajectories using the current policy in the learned world model."""
    policy.eval()
    world_model.eval()

    for _ in range(num_trajectories):
        state = world_model.initialize(batch_size=1)["belief"].to(device)
        states, actions, rewards, log_probs, values, constraint_values = [], [], [], [], [], []

        for _ in range(max_horizon):
            with torch.no_grad():
                policy_out = policy(state)
                action = policy_out["action"]
                log_prob = policy_out["log_prob"]
                value = policy_out["value"]

                step_result = world_model.step(state, action.unsqueeze(-1).float())
                reward = step_result.get("reward", torch.zeros(1, device=device))

            states.append(state.squeeze(0).cpu())
            actions.append(action.item())
            rewards.append(reward.item())
            log_probs.append(log_prob.item())
            values.append(value.item())
            constraint_values.append(0.0)  # Placeholder

            state = step_result["next_state_mean"]

        trajectory = Trajectory(
            states=torch.stack(states),
            actions=torch.tensor(actions),
            rewards=torch.tensor(rewards),
            log_probs=torch.tensor(log_probs),
            values=torch.tensor(values),
            constraint_values=torch.tensor(constraint_values),
        )
        buffer.add(trajectory)


def main():
    parser = argparse.ArgumentParser(description="Train screening policy with CPO")
    parser.add_argument("--epochs", type=int, default=500)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--trajectories-per-epoch", type=int, default=64)
    parser.add_argument("--max-horizon", type=int, default=30)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=str, default="outputs/policy")
    parser.add_argument("--world-model-ckpt", type=str, required=False)
    parser.add_argument("--use-mcts", action="store_true")
    args = parser.parse_args()

    set_seed(args.seed)
    device = get_device()

    policy = PolicyNetwork().to(device)
    world_model = ScreeningWorldModel().to(device)
    reward_model = RewardModel().to(device)
    constraint_checker = ConstraintChecker()
    buffer = TrajectoryBuffer(capacity=10000)

    if args.world_model_ckpt:
        from screenroute.utils.checkpointing import load_checkpoint
        load_checkpoint(Path(args.world_model_ckpt), world_model, map_location=device)

    cpo = CPOOptimizer(policy=policy, lr=args.lr)

    if args.use_mcts:
        planner = MCTSPlanner(
            world_model=world_model,
            policy_network=policy,
        )
        print("MCTS planner enabled for action selection")

    print(f"Training screening policy on {device}")
    print(f"Policy parameters: {sum(p.numel() for p in policy.parameters()):,}")
    print("NOTE: Requires pre-trained world model checkpoint")


if __name__ == "__main__":
    main()
