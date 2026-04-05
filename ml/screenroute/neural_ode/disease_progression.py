# made by murari ambati
"""Neural ODE for continuous-time disease progression modeling.

Models breast cancer natural history as a continuous dynamical system
using Neural Ordinary Differential Equations, enabling simulation at
arbitrary time points and learning latent disease trajectories.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F


class ODEFunc(nn.Module):
    """Neural network defining the dynamics dx/dt = f(x, t)."""

    def __init__(self, latent_dim: int = 64, hidden_dim: int = 128):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(latent_dim + 1, hidden_dim),  # +1 for time
            nn.Tanh(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.Tanh(),
            nn.Linear(hidden_dim, latent_dim),
        )

    def forward(self, t: torch.Tensor, x: torch.Tensor) -> torch.Tensor:
        t_expand = t.expand(x.size(0), 1) if t.dim() == 0 else t
        tx = torch.cat([x, t_expand], dim=-1)
        return self.net(tx)


class EulerODESolver:
    """Fixed-step Euler solver for Neural ODE (no torchdiffeq dependency)."""

    def __init__(self, func: ODEFunc, step_size: float = 0.01):
        self.func = func
        self.step_size = step_size

    def solve(
        self, x0: torch.Tensor, t_span: torch.Tensor
    ) -> torch.Tensor:
        """Solve the ODE from t_span[0] to t_span[-1].

        Returns tensor of shape (len(t_span), batch, latent_dim).
        """
        n_steps = max(1, int((t_span[-1] - t_span[0]).item() / self.step_size))
        dt = (t_span[-1] - t_span[0]) / n_steps

        trajectory = [x0]
        x = x0
        current_t = t_span[0]
        eval_idx = 1

        for step in range(n_steps):
            dx = self.func(current_t.unsqueeze(0), x)
            x = x + dt * dx
            current_t = current_t + dt

            # Record at evaluation times
            while eval_idx < len(t_span) and current_t >= t_span[eval_idx]:
                trajectory.append(x)
                eval_idx += 1

        while len(trajectory) < len(t_span):
            trajectory.append(x)

        return torch.stack(trajectory)


class RungeKuttaSolver:
    """4th-order Runge-Kutta solver for higher accuracy."""

    def __init__(self, func: ODEFunc, step_size: float = 0.01):
        self.func = func
        self.step_size = step_size

    def solve(
        self, x0: torch.Tensor, t_span: torch.Tensor
    ) -> torch.Tensor:
        n_steps = max(1, int((t_span[-1] - t_span[0]).item() / self.step_size))
        dt = (t_span[-1] - t_span[0]) / n_steps

        trajectory = [x0]
        x = x0
        current_t = t_span[0]
        eval_idx = 1

        for _ in range(n_steps):
            t_tensor = current_t.unsqueeze(0)
            k1 = self.func(t_tensor, x)
            k2 = self.func(t_tensor + dt / 2, x + dt / 2 * k1)
            k3 = self.func(t_tensor + dt / 2, x + dt / 2 * k2)
            k4 = self.func(t_tensor + dt, x + dt * k3)
            x = x + (dt / 6) * (k1 + 2 * k2 + 2 * k3 + k4)
            current_t = current_t + dt

            while eval_idx < len(t_span) and current_t >= t_span[eval_idx]:
                trajectory.append(x)
                eval_idx += 1

        while len(trajectory) < len(t_span):
            trajectory.append(x)

        return torch.stack(trajectory)


@dataclass
class DiseaseState:
    """Interpretable disease state decoded from latent trajectory."""
    tumor_volume_log: float  # log(mm^3)
    proliferation_rate: float  # cells/day
    invasion_score: float  # 0-1
    angiogenesis_score: float  # 0-1
    immune_response: float  # 0-1
    hormone_sensitivity: float  # 0-1
    stage_probabilities: list[float]  # [normal, DCIS, stage_I, stage_II, stage_III, stage_IV]


class DiseaseProgressionEncoder(nn.Module):
    """Encode observed clinical data into initial latent disease state."""

    def __init__(self, obs_dim: int = 32, latent_dim: int = 64):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(obs_dim, 128),
            nn.GELU(),
            nn.Linear(128, 128),
            nn.GELU(),
        )
        self.mu = nn.Linear(128, latent_dim)
        self.logvar = nn.Linear(128, latent_dim)

    def forward(
        self, obs: torch.Tensor
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        h = self.encoder(obs)
        mu = self.mu(h)
        logvar = self.logvar(h)
        std = torch.exp(0.5 * logvar)
        eps = torch.randn_like(std)
        z = mu + eps * std
        return z, mu, logvar


class DiseaseProgressionDecoder(nn.Module):
    """Decode latent trajectory to observable disease states."""

    def __init__(self, latent_dim: int = 64):
        super().__init__()
        self.tumor_head = nn.Sequential(
            nn.Linear(latent_dim, 32), nn.GELU(), nn.Linear(32, 1)
        )
        self.stage_head = nn.Sequential(
            nn.Linear(latent_dim, 32), nn.GELU(), nn.Linear(32, 6)
        )
        self.biomarker_head = nn.Sequential(
            nn.Linear(latent_dim, 32), nn.GELU(), nn.Linear(32, 5), nn.Sigmoid()
        )
        self.detection_head = nn.Sequential(
            nn.Linear(latent_dim, 32), nn.GELU(), nn.Linear(32, 1), nn.Sigmoid()
        )

    def forward(self, z: torch.Tensor) -> dict[str, torch.Tensor]:
        return {
            "tumor_volume_log": self.tumor_head(z).squeeze(-1),
            "stage_probs": F.softmax(self.stage_head(z), dim=-1),
            "biomarkers": self.biomarker_head(z),
            "detection_prob": self.detection_head(z).squeeze(-1),
        }


class NeuralODEDiseaseModel(nn.Module):
    """Neural ODE for continuous-time breast cancer progression.

    Components:
    - Variational encoder: maps observations -> latent z0
    - Neural ODE: evolves z0 through time
    - Decoder: maps latent trajectory -> observable states
    - Screening effect: models impact of detection/intervention
    """

    def __init__(
        self,
        obs_dim: int = 32,
        latent_dim: int = 64,
        hidden_dim: int = 128,
        solver: str = "rk4",
        step_size: float = 0.01,
    ):
        super().__init__()
        self.latent_dim = latent_dim
        self.encoder = DiseaseProgressionEncoder(obs_dim, latent_dim)
        self.decoder = DiseaseProgressionDecoder(latent_dim)
        self.ode_func = ODEFunc(latent_dim, hidden_dim)

        if solver == "rk4":
            self.solver = RungeKuttaSolver(self.ode_func, step_size)
        else:
            self.solver = EulerODESolver(self.ode_func, step_size)

        # Screening intervention effect
        self.intervention_net = nn.Sequential(
            nn.Linear(latent_dim + 4, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, latent_dim),
        )

    def forward(
        self,
        obs: torch.Tensor,
        eval_times: torch.Tensor,
        intervention_times: torch.Tensor | None = None,
        intervention_types: torch.Tensor | None = None,
    ) -> dict[str, Any]:
        z0, mu, logvar = self.encoder(obs)

        if intervention_times is None:
            trajectory = self.solver.solve(z0, eval_times)
        else:
            trajectory = self._solve_with_interventions(
                z0, eval_times, intervention_times, intervention_types
            )

        # Decode each time point
        T = trajectory.size(0)
        flat = trajectory.view(-1, self.latent_dim)
        decoded = self.decoder(flat)

        B = obs.size(0)
        result = {
            k: v.view(T, B, *v.shape[1:])
            for k, v in decoded.items()
        }
        result["latent_trajectory"] = trajectory
        result["mu"] = mu
        result["logvar"] = logvar
        return result

    def _solve_with_interventions(
        self,
        z0: torch.Tensor,
        eval_times: torch.Tensor,
        intervention_times: torch.Tensor,
        intervention_types: torch.Tensor,
    ) -> torch.Tensor:
        trajectory = []
        z = z0
        prev_t = eval_times[0]

        for t in eval_times:
            segment = torch.stack([prev_t, t])
            seg_traj = self.solver.solve(z, segment)
            z = seg_traj[-1]

            # Apply interventions at this time
            mask = (intervention_times >= prev_t) & (intervention_times < t)
            if mask.any():
                interv_types = intervention_types[mask]
                interv_input = torch.cat([z, interv_types], dim=-1)
                z = z + self.intervention_net(interv_input)

            trajectory.append(z)
            prev_t = t

        return torch.stack(trajectory)

    def predict_progression(
        self,
        obs: torch.Tensor,
        years_ahead: float = 10.0,
        n_steps: int = 120,
    ) -> dict[str, torch.Tensor]:
        """Predict disease progression trajectory over future years."""
        eval_times = torch.linspace(0, years_ahead, n_steps)
        return self.forward(obs, eval_times)


class NeuralODELoss(nn.Module):
    """Loss for Neural ODE disease model: reconstruction + KL + staging."""

    def __init__(self, kl_weight: float = 0.01, stage_weight: float = 2.0):
        super().__init__()
        self.kl_weight = kl_weight
        self.stage_weight = stage_weight

    def forward(
        self,
        outputs: dict[str, torch.Tensor],
        targets: dict[str, torch.Tensor],
    ) -> dict[str, torch.Tensor]:
        # Reconstruction loss
        recon_loss = F.mse_loss(
            outputs["tumor_volume_log"], targets["tumor_volume_log"]
        )

        # Stage classification
        stage_loss = F.cross_entropy(
            outputs["stage_probs"].view(-1, 6),
            targets["stage_labels"].view(-1),
        )

        # Detection probability
        detect_loss = F.binary_cross_entropy(
            outputs["detection_prob"],
            targets["detected"],
        )

        # KL divergence
        kl_loss = -0.5 * torch.mean(
            1 + outputs["logvar"] - outputs["mu"].pow(2) - outputs["logvar"].exp()
        )

        total = recon_loss + self.stage_weight * stage_loss + detect_loss + self.kl_weight * kl_loss

        return {
            "total": total,
            "reconstruction": recon_loss,
            "stage": stage_loss,
            "detection": detect_loss,
            "kl": kl_loss,
        }
