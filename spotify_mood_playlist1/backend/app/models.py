from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Text
from sqlalchemy.sql import func
from .database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    spotify_user_id = Column(String(255), unique=True, index=True, nullable=False)
    display_name = Column(String(255))
    email = Column(String(255), unique=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class SpotifyToken(Base):
    __tablename__ = "spotify_tokens"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    access_token = Column(Text, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)

class RecentTrack(Base):
    __tablename__ = "recent_tracks"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    track_id = Column(String(255), nullable=False)
    track_name = Column(String(255))
    artist_name = Column(String(255))
    artist_id = Column(String(255))
    played_at = Column(DateTime(timezone=True))
    duration_ms = Column(Integer)
    popularity = Column(Integer)

class TopItem(Base):
    __tablename__ = "top_items"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    spotify_id = Column(String(255), nullable=False)
    item_type = Column(String(50))  
    name = Column(String(255))  
    rank_order = Column(Integer) 
    term_range = Column(String(50))  
    popularity = Column(Integer)

class PlaylistRequest(Base):
    __tablename__ = "playlist_requests"
    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, ForeignKey("playlist_requests.id", ondelete="CASCADE"), nullable=False)
    spotify_playlist_id = Column(String(255))
    playlist_name = Column(String(255))
    total_duration_ms = Column(Integer) 
    created_at = Column(DateTime(timezone=True), server_default=func.now())