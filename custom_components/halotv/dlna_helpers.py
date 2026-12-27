"""DIDL-Lite metadata helpers for DLNA playback (adapted from xiaomi_tv)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.components.media_player import MediaType

MEDIA_METADATA_DIDL: Mapping[str, str] = {
    "subtitle": "longDescription",
    "releaseDate": "date",
    "studio": "publisher",
    "season": "episodeSeason",
    "episode": "episodeNumber",
    "albumName": "album",
    "trackNumber": "originalTrackNumber",
}

MEDIA_UPNP_CLASS_MAP: Mapping[Any, str] = {
    MediaType.ALBUM: "object.container.album.musicAlbum",
    MediaType.ARTIST: "object.container.person.musicArtist",
    MediaType.CHANNEL: "object.item.videoItem.videoBroadcast",
    MediaType.CHANNELS: "object.container.channelGroup",
    MediaType.COMPOSER: "object.container.person.musicArtist",
    MediaType.CONTRIBUTING_ARTIST: "object.container.person.musicArtist",
    MediaType.EPISODE: "object.item.epgItem.videoProgram",
    MediaType.GENRE: "object.container.genre",
    MediaType.IMAGE: "object.item.imageItem",
    MediaType.MOVIE: "object.item.videoItem.movie",
    MediaType.MUSIC: "object.item.audioItem.musicTrack",
    MediaType.PLAYLIST: "object.item.playlistItem",
    MediaType.PODCAST: "object.item.audioItem.audioBook",
    MediaType.SEASON: "object.item.epgItem.videoProgram",
    MediaType.TRACK: "object.item.audioItem.musicTrack",
    MediaType.TVSHOW: "object.item.videoItem.videoBroadcast",
    MediaType.URL: "object.item.bookmarkItem",
    MediaType.VIDEO: "object.item.videoItem",
}


async def play_media(dlna: Any, media_type: str, media_id: str, title: str = "HaloTV - HomeAssistant") -> None:
    """Send a play command to the UPnP/DLNA renderer."""
    metadata = {}
    for hass_key, didl_key in MEDIA_METADATA_DIDL.items():
        if hass_key in metadata:
            metadata[didl_key] = metadata.pop(hass_key)
    didl_metadata = await dlna.construct_play_media_metadata(
        media_url=media_id,
        media_title=title,
        override_upnp_class=MEDIA_UPNP_CLASS_MAP.get(media_type),
        meta_data=metadata,
    )
    if dlna.can_stop:
        await dlna.async_stop()
    await dlna.async_set_transport_uri(media_id, title, didl_metadata)
