# Spotify Playlist Creator

A full-stack application that creates personalized Spotify playlists based on user mood and activity. The app combines user preference analysis with intelligent recommendations to generate curated playlists that match your current state of mind.

## 🎵 Features

- **Mood & Activity-Based Playlists**: Generate playlists based on your current mood and activity
- **Cross-Platform**: Available on Flutter (iOS, Android, Web, Windows, Linux, macOS)
- **Intelligent Recommendations**: Uses ML algorithms to recommend tracks based on user history
- **Spotify Integration**: Direct integration with Spotify Web API
- **User Personalization**: Analyzes user's top tracks, artists, and recently played songs

## 📁 Project Structure

```
spotify-playlist-creator/
├── spotify/                    # Flutter Frontend
│   ├── lib/                   # Dart source code
│   ├── android/               # Android configuration
│   ├── ios/                   # iOS configuration
│   ├── web/                   # Web configuration
│   ├── windows/               # Windows configuration
│   ├── linux/                 # Linux configuration
│   ├── macos/                 # macOS configuration
│   └── pubspec.yaml           # Flutter dependencies
│
├── spotify_mood_playlist1/    # Python Backend
│   ├── backend/
│   │   ├── app/
│   │   │   ├── main.py        # FastAPI application
│   │   │   ├── services/      # Business logic
│   │   │   ├── models.py      # Data models
│   │   │   ├── config.py      # Configuration
│   │   │   └── database.py    # Database setup
│   │   └── ...
│   ├── data/                  # Data storage
│   └── requirements.txt       # Python dependencies
│
├── .gitignore
└── README.md
```

## 🚀 Getting Started

### Prerequisites

- **Frontend**: Flutter SDK 3.11+ 
- **Backend**: Python 3.8+
- **Spotify Developer Account**: Required for API credentials

### Backend Setup

1. **Navigate to backend directory**:
   ```bash
   cd spotify_mood_playlist1
   ```

2. **Create virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**:
   Create a `.env` file in `spotify_mood_playlist1/` with:
   ```
   SPOTIFY_CLIENT_ID=your_client_id
   SPOTIFY_CLIENT_SECRET=your_client_secret
   SPOTIFY_REDIRECT_URI=http://localhost:8000/auth/callback
   ```

5. **Run the server**:
   ```bash
   uvicorn backend.app.main:app --reload
   ```

   The API will be available at `http://localhost:8000`

### Frontend Setup

1. **Navigate to frontend directory**:
   ```bash
   cd spotify
   ```

2. **Get Flutter dependencies**:
   ```bash
   flutter pub get
   ```

3. **Update API endpoint**:
   Edit `lib/service/api_service.dart` and update the base URL to your backend server

4. **Run the app**:
   ```bash
   flutter run
   ```

## 🔌 API Endpoints

### Authentication
- `GET /auth/login` - Get Spotify authorization URL
- `GET /auth/callback` - Spotify callback handler

### Playlist Generation
- `POST /playlist/generate` - Generate playlist based on mood and activity

**Request body**:
```json
{
  "access_token": "spotify_token",
  "activity": "workout",
  "mood": "energetic",
  "duration_minutes": 60
}
```

## 🛠️ Technology Stack

### Frontend
- **Flutter**: Cross-platform mobile and desktop framework
- **Dart**: Programming language
- **HTTP**: For API communication
- **Google Fonts**: Custom typography

### Backend
- **FastAPI**: Modern Python web framework
- **Pydantic**: Data validation
- **Scikit-learn**: Machine learning library
- **NumPy & Pandas**: Data processing
- **Gensim**: NLP and word embeddings
- **Uvicorn**: ASGI web server

## 📊 How It Works

1. **User Authentication**: Users sign in with their Spotify account
2. **Data Collection**: App fetches user's recently played songs, top tracks, and favorite artists
3. **ML Analysis**: Backend analyzes user preferences and generates playlist candidates
4. **Personalization**: System ranks candidates based on mood, activity, and duration
5. **Playlist Creation**: Final playlist is created in user's Spotify account

## 🤝 Contributing

Contributions are welcome! To contribute:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙋 Support

For support, please open an issue on GitHub or contact the project maintainers.

## 📚 Additional Documentation

- [Frontend README](./spotify/README.md) - Flutter app specific documentation
- [Backend README](./spotify_mood_playlist1/README.md) - FastAPI backend documentation
- [Spotify Web API Docs](https://developer.spotify.com/documentation/web-api)

---

**Happy Playlisting! 🎶**
