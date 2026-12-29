"""Tests unitarios para `configurar_renderizador_wsl` en bootstrap."""

from pathlib import Path

from odin.bootstrap import configurar_renderizador_wsl


def test_linux_nativo_sin_dxg_no_modifica_entorno(tmp_path: Path) -> None:
    env: dict[str, str] = {}
    asignadas = configurar_renderizador_wsl(
        entorno=env,
        ruta_dxg=tmp_path / "dxg-inexistente",
        ruta_lib_wsl=tmp_path / "lib",
        ruta_runtime_wslg=tmp_path / "runtime",
    )
    assert asignadas == {}
    assert env == {}


def test_respeta_gsk_renderer_explicito_cpu_cairo(tmp_path: Path) -> None:
    dxg = tmp_path / "dxg"
    dxg.touch()
    env = {"GSK_RENDERER": "cairo"}
    asignadas = configurar_renderizador_wsl(
        entorno=env,
        ruta_dxg=dxg,
        ruta_lib_wsl=tmp_path / "lib",
        ruta_runtime_wslg=tmp_path / "runtime",
    )
    assert asignadas == {}
    assert env == {"GSK_RENDERER": "cairo"}


def test_wsl_con_dxg_configura_gl_d3d12_y_runtime(tmp_path: Path) -> None:
    dxg = tmp_path / "dxg"
    dxg.touch()
    lib_wsl = tmp_path / "wsl_lib"
    lib_wsl.mkdir()
    runtime_wslg = tmp_path / "wslg_runtime"
    runtime_wslg.mkdir()
    env = {
        "XDG_RUNTIME_DIR": str(tmp_path / "run_inexistente"),
        "WAYLAND_DISPLAY": "wayland-0",
        "LD_LIBRARY_PATH": "/usr/local/lib",
    }

    asignadas = configurar_renderizador_wsl(
        entorno=env,
        ruta_dxg=dxg,
        ruta_lib_wsl=lib_wsl,
        ruta_runtime_wslg=runtime_wslg,
    )

    assert env["GSK_RENDERER"] == "gl"
    assert env["GALLIUM_DRIVER"] == "d3d12"
    assert env["LD_LIBRARY_PATH"] == f"{lib_wsl}:/usr/local/lib"
    assert env["XDG_RUNTIME_DIR"] == str(runtime_wslg)
    assert set(asignadas) == {
        "GSK_RENDERER",
        "GALLIUM_DRIVER",
        "LD_LIBRARY_PATH",
        "XDG_RUNTIME_DIR",
    }


def test_no_duplica_ruta_wsl_en_ld_library_path(tmp_path: Path) -> None:
    dxg = tmp_path / "dxg"
    dxg.touch()
    lib_wsl = tmp_path / "wsl_lib"
    lib_wsl.mkdir()
    env = {"LD_LIBRARY_PATH": f"/otro:{lib_wsl}"}

    asignadas = configurar_renderizador_wsl(
        entorno=env,
        ruta_dxg=dxg,
        ruta_lib_wsl=lib_wsl,
        ruta_runtime_wslg=tmp_path / "inexistente",
    )

    assert "LD_LIBRARY_PATH" not in asignadas
    assert env["LD_LIBRARY_PATH"] == f"/otro:{lib_wsl}"
