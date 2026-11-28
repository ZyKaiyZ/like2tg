import asyncio
from pathlib import Path
from typing import Final

import httpx
from loguru import logger

_CHUNK_SIZE: Final[int] = 65536
_DEFAULT_HEADERS: Final[dict[str, str]] = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://x.com/",
}


def _resolve_headers(custom_headers: dict[str, str] | None) -> dict[str, str]:
    headers = dict(_DEFAULT_HEADERS)
    if custom_headers:
        headers.update(custom_headers)
    return headers


def _validate_downloaded_file(path: Path, max_bytes: int, label: str) -> Path | None:
    if not path.exists() or path.stat().st_size == 0:
        logger.warning(f"Downloaded media is empty: {label}")
        return None
    if path.stat().st_size > max_bytes:
        logger.warning(f"Downloaded media exceeds size limit ({max_bytes} bytes): {label}")
        return None
    return path


async def _run_ffmpeg_remux(url: str, dest_path: Path, headers: dict[str, str], timeout: float) -> bool:
    cmd = [
        "ffmpeg",
        "-y",
        "-headers",
        "".join(f"{key}: {value}\r\n" for key, value in headers.items()),
        "-i",
        url,
        "-c",
        "copy",
        "-movflags",
        "+faststart",
        str(dest_path),
    ]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    if proc.returncode != 0:
        err_tail = stderr.decode(errors="ignore")[-300:]
        logger.warning(f"ffmpeg m3u8 remux failed: {err_tail}")
        return False
    return True


async def _download_m3u8_to_mp4(
    url: str,
    dest_path: Path,
    headers: dict[str, str],
    max_bytes: int,
    timeout: float,
) -> Path | None:
    try:
        ok = await _run_ffmpeg_remux(url, dest_path, headers, timeout)
        if not ok:
            return None
        return _validate_downloaded_file(dest_path, max_bytes, label=dest_path.name)
    except Exception as exc:
        logger.warning(f"m3u8 download error for {url}: {exc}")
        return None


async def _stream_to_file(client: httpx.AsyncClient, url: str, dest_path: Path, max_bytes: int) -> bool:
    total_bytes = 0
    async with client.stream("GET", url) as resp:
        resp.raise_for_status()
        with dest_path.open("wb") as file_obj:
            async for chunk in resp.aiter_bytes(chunk_size=_CHUNK_SIZE):
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    logger.warning(f"Media stream exceeded limit while downloading: {url}")
                    return False
                file_obj.write(chunk)
    return True


async def _download_http_file(
    url: str,
    dest_path: Path,
    headers: dict[str, str],
    max_bytes: int,
    timeout: float,
) -> Path | None:
    try:
        async with httpx.AsyncClient(
            headers=headers,
            timeout=timeout,
            follow_redirects=True,
        ) as client:
            streamed = await _stream_to_file(client, url, dest_path, max_bytes)
            if not streamed:
                return None
        return _validate_downloaded_file(dest_path, max_bytes, label=url)
    except Exception as exc:
        logger.warning(f"HTTP media download failed for {url}: {exc}")
        return None


async def download_media_file(
    url: str,
    dest_path: Path,
    is_video: bool,
    max_bytes: int,
    timeout: float = 30.0,
    headers: dict[str, str] | None = None,
) -> Path | None:
    """
    Download a media file from the given URL to the specified destination path.
    Args:
        url (str): The URL of the media file.
        dest_path (Path): The destination path to save the downloaded file.
        is_video (bool): Whether the media file is a video.
        max_bytes (int): The maximum allowed size of the downloaded file in bytes.
        timeout (float, optional): The timeout for the download operation. Defaults to 30.0.
        headers (dict[str, str] | None, optional): Additional headers for the request. Defaults to None.
    Returns:
        Path | None: The path to the downloaded file if successful, None otherwise.
    """
    resolved_headers = _resolve_headers(headers)
    clean_path = url.split("?", maxsplit=1)[0].lower()
    if is_video and clean_path.endswith(".m3u8"):
        return await _download_m3u8_to_mp4(
            url,
            dest_path,
            headers=resolved_headers,
            max_bytes=max_bytes,
            timeout=timeout,
        )
    return await _download_http_file(
        url,
        dest_path,
        headers=resolved_headers,
        max_bytes=max_bytes,
        timeout=timeout,
    )
