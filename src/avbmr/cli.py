from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

import typer

app = typer.Typer(help="Remove background music from one video while retaining speech.")
VIDEO_EXTENSIONS = {".mp4", ".mkv", ".mov", ".m4v", ".avi", ".webm"}


def make_output_path(input_path: Path, name: Optional[str] = None) -> Path:
    """Return output path next to input, preserving the input extension."""
    if name is None:
        stem = f"{input_path.stem}.speech"
    else:
        stem = name.strip()
        if not stem:
            raise ValueError("--name cannot be empty.")
        if Path(stem).name != stem or stem in {".", ".."}:
            raise ValueError("--name must be a filename, not a path.")
        if stem.lower().endswith(input_path.suffix.lower()):
            stem = stem[:-len(input_path.suffix)]
        if not stem:
            raise ValueError("--name must contain a filename before the extension.")
    return input_path.with_name(f"{stem}{input_path.suffix}")


def run_checked(command: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(command, check=True, text=True)


def has_audio(video: Path) -> bool:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a",
         "-show_entries", "stream=index", "-of", "json", str(video)],
        check=True, capture_output=True, text=True
    )
    return bool(json.loads(result.stdout).get("streams", []))


def process_video(video: Path, destination: Path, model: str = "htdemucs",
                  device: str = "cpu", overwrite: bool = False) -> Path:
    if destination.exists() and not overwrite:
        raise FileExistsError(f"Output exists (use --overwrite): {destination}")
    if not has_audio(video):
        raise ValueError(f"No audio stream found: {video}")

    with tempfile.TemporaryDirectory(prefix="avbmr-") as tmp:
        work = Path(tmp)
        extracted = work / "source.wav"
        separated_dir = work / "separated"

        run_checked([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(video), "-map", "0:a:0", "-vn",
            "-acodec", "pcm_s16le", "-ar", "44100", "-ac", "2",
            str(extracted)
        ])
        run_checked([
            "python", "-m", "demucs", "--two-stems=vocals",
            "-n", model, "--device", device, "--out", str(separated_dir),
            str(extracted)
        ])

        vocals = separated_dir / model / "source" / "vocals.wav"
        if not vocals.is_file():
            raise RuntimeError(f"Demucs did not produce expected vocals file: {vocals}")

        partial = destination.with_name(destination.stem + ".partial" + destination.suffix)
        try:
            run_checked([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(video), "-i", str(vocals),
                "-map", "0:v:0", "-map", "1:a:0",
                "-map_metadata", "0", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k",
                "-movflags", "+faststart", str(partial)
            ])
            if not partial.is_file() or partial.stat().st_size == 0:
                raise RuntimeError("FFmpeg produced an empty output.")
            if destination.exists() and not overwrite:
                raise FileExistsError(f"Output exists: {destination}")
            partial.replace(destination)
        finally:
            if partial.exists():
                partial.unlink()
    return destination


@app.command()
def main(
    input_path: Path = typer.Argument(..., exists=True, file_okay=True,
                                      dir_okay=False, readable=True,
                                      help="One video file in the mounted working directory."),
    name: Optional[str] = typer.Option(None, "--name", "-n",
                                       help="Output filename without extension. Defaults to INPUT.speech."),
    model: str = typer.Option("htdemucs", help="Demucs model name."),
    device: str = typer.Option("cpu", help="Demucs device. Use cpu in Docker on macOS."),
    overwrite: bool = typer.Option(False, help="Replace output file if it already exists."),
) -> None:
    """Process exactly one video and save the result beside the source video."""
    if input_path.suffix.lower() not in VIDEO_EXTENSIONS:
        raise typer.BadParameter(f"Unsupported video extension: {input_path.suffix}")
    try:
        destination = make_output_path(input_path, name)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc

    typer.echo(f"[INPUT]  {input_path}")
    typer.echo(f"[OUTPUT] {destination}")
    try:
        result = process_video(input_path, destination, model, device, overwrite)
    except FileExistsError as exc:
        typer.echo(f"[ERROR] {exc}", err=True)
        raise typer.Exit(code=3)
    except Exception as exc:
        typer.echo(f"[FAIL] {input_path}: {exc}", err=True)
        raise typer.Exit(code=2)
    typer.echo(f"[OK] {result}")


if __name__ == "__main__":
    app()
