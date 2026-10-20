"""Keep official installation tests out of the real JiuwenSwarm workspace."""
import pytest
import career_sim_runner.install as installer


@pytest.fixture(autouse=True)
def isolate_installation(request, tmp_path, monkeypatch):
    if request.node.module.__name__.endswith("test_install"):
        runtime = tmp_path / "runtime"
        workspace = tmp_path / "instance"
        runtime.mkdir()
        workspace.mkdir()
        monkeypatch.setattr(installer, "ensure_runtime_dirs", lambda: None)
        monkeypatch.setattr(installer, "ensure_instance_initialized", lambda: workspace)
        monkeypatch.setattr(installer, "active_install_path", lambda: runtime / "active_install.json")
        monkeypatch.setattr(installer, "jiuwenswarm_data_dir", lambda: workspace)
        monkeypatch.setattr(installer, "jiuwenswarm_skills_state_path", lambda: runtime / "skills_state.json")
