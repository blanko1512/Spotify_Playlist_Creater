# Spotify Playlist Creator - Backend API

FastAPI-based backend for generating intelligent Spotify playlists using machine learning algorithms.

## 🔧 Technology Stack

- **FastAPI**: Modern Python web framework
- **Pydantic**: Data validation and settings management
- **Uvicorn**: ASGI web server
- **Scikit-learn**: Machine learning algorithms
- **NumPy & Pandas**: Data processing and analysis
- **Gensim**: Word embeddings and NLP
- **Requests**: HTTP client for Spotify API

## 📦 Requirements

- Python 3.8+
- pip (Python package manager)
- Virtual environment (recommended)

## 🚀 Setup & Installation

### 1. Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the `spotify_mood_playlist1/` directory:

```
SPOTIFY_CLIENT_ID=your_spotify_client_id
SPOTIFY_CLIENT_SECRET=your_spotify_client_secret
SPOTIFY_REDIRECT_URI=http://localhost:8000/auth/callback
DATABASE_URL=sqlite:///./spotify_playlists.db
DEBUG=True
```

**Get Spotify Credentials:**
1. Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
2. Create a new application
3. Copy Client ID and Client Secret
4. Set Redirect URI to `http://localhost:8000/auth/callback`

### 4. Run the Server

```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

Server will be available at: `http://localhost:8000`

## 📚 API Documentation

### Interactive API Docs
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

### Endpoints

#### Authentication
- `GET /auth/login` - Initiate Spotify OAuth flow
  - Returns: `{ "auth_url": "https://accounts.spotify.com/authorize?..." }`

- `GET /auth/callback` - OAuth callback handler
  - Query params: `code` (authorization code from Spotify)
  - Returns: `{ "access_token": "..." }`

#### Playlist Generation
- `POST /playlist/generate` - Generate playlist based on mood and activity
  - **Request Body**:
    ```json
    {
      "access_token": "spotify_access_token",
      "activity": "workout",
      "mood": "energetic",
      "duration_minutes": 60
    }
    ```
  - **Response**:
    ```json
    {
      "playlist_id": "spotify_playlist_id",
      "name": "Generated Playlist Name",
      "tracks": [
        {
          "id": "track_id",
          "name": "Track Name",
          "artist": "Artist Name",
          "duration_ms": 240000
        }
      ],
      "total_duration_ms": 3600000
    }
    ```

## 📂 Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application
│   ├── config.py               # Configuration management
│   ├── database.py             # Database setup
│   ├── models.py               # Pydantic models
│   └── services/
│       ├── spotify_service.py   # Spotify API integration
│       ├── recommender.py       # ML recommendation engine
│       ├── ml_ranker.py         # ML ranking algorithm
│       ├── feature_engineering.py # Feature extraction
│       ├── personalization.py   # User personalization
│       ├── duration_builder.py  # Duration management
│       ├── data_loader.py       # Data loading utilities
│       ├── vector_store.py      # Vector storage for embeddings
│       └── train_song2vec.py    # Song embedding training
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## 🎯 Core Features

### 1. Spotify Integration
- OAuth 2.0 authentication
- Fetch user profile, recently played, top tracks and artists
- Create and manage playlists
- Search and recommend tracks

### 2. ML-Powered Recommendations
- Analyzes user music preferences
- Generates multiple playlist candidates
- Uses Song2Vec embeddings for similarity
- Ranks playlists based on mood and activity

### 3. Activity & Mood Mapping
- Maps moods to audio features (tempo, energy, danceability)
- Generates activity-specific playlists
- Optimizes for specified duration

## 🔄 Request Flow

1. **Frontend** → Requests playlist generation with mood/activity
2. **Authentication** → Validates Spotify access token
3. **Data Collection** → Fetches user's listening history
4. **Feature Engineering** → Extracts audio features from tracks
5. **Candidate Generation** → Creates multiple playlist candidates
6. **ML Ranking** → Ranks candidates based on preferences
7. **Playlist Creation** → Creates selected playlist in Spotify
8. **Response** → Returns playlist details to frontend

## 🧪 Testing

### Manual Testing
Use the interactive API docs at `http://localhost:8000/docs`

### Using cURL
```bash
# Get auth URL
curl http://localhost:8000/auth/login

# Generate playlist
curl -X POST http://localhost:8000/playlist/generate \
  -H "Content-Type: application/json" \
  -d '{
    "access_token": "spotify_token",
    "activity": "workout",
    "mood": "energetic",
    "duration_minutes": 60
  }'
```

## 🐛 Troubleshooting

### Issue: "Invalid Client ID"
- Verify SPOTIFY_CLIENT_ID is set correctly in .env
- Check credentials in Spotify Developer Dashboard

### Issue: "Redirect URI mismatch"
- Ensure SPOTIFY_REDIRECT_URI matches Spotify Dashboard settings
- Default should be: `http://localhost:8000/auth/callback`

### Issue: Database errors
- Delete existing database file: `rm spotify_playlists.db`
- Reinitialize with next request

### Issue: CORS errors
- Ensure frontend is making requests from correct origin
- Check CORS configuration in FastAPI app

## 📊 Performance Optimization

- ML model caching for faster recommendations
- Vector store optimization for similarity search
- Request batching for Spotify API calls
- Database indexing on frequently queried fields

## 🔐 Security

- OAuth 2.0 for secure authentication
- Environment variables for sensitive credentials
- Input validation via Pydantic
- HTTPS recommended for production

## 📈 Scaling

For production deployment:
- Use production ASGI server (Gunicorn + Uvicorn)
- Set up PostgreSQL database
- Configure Redis for caching
- Use load balancer (Nginx/HAProxy)
- Set up monitoring and logging

## 🚀 Deployment

### Using Docker
```dockerfile
FROM python:3.11
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Using Heroku
```bash
git push heroku main
```

## 📚 Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com)
- [Spotify Web API Docs](https://developer.spotify.com/documentation/web-api)
- [Scikit-learn Documentation](https://scikit-learn.org)
- [Pydantic Documentation](https://docs.pydantic.dev)

## 📝 Development Tips

### Enable Debug Mode
Set `DEBUG=True` in .env file

### View API Requests
Check terminal output for request logs

### Generate New Embeddings
```bash
python -m backend.app.services.train_song2vec
```

## 🤝 Contributing

1. Create a feature branch
2. Make your changes
3. Add tests for new functionality
4. Submit a pull request

## 📞 Support

For issues or questions, please create an issue on the repository.
