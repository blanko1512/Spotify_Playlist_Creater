# Spotify Playlist Creator - Flutter Frontend

Cross-platform mobile and desktop application for creating personalized Spotify playlists using the Flutter framework.

## 📱 Supported Platforms

- ✅ iOS
- ✅ Android
- ✅ Web
- ✅ Windows
- ✅ Linux
- ✅ macOS

## 🔧 Technology Stack

- **Flutter**: 3.11.5+
- **Dart**: 3.11.5+
- **HTTP**: For API communication
- **Google Fonts**: Typography
- **URL Launcher**: For OAuth callbacks

## 📦 Dependencies

- `http`: ^1.2.2 - HTTP client for API calls
- `google_fonts`: ^6.2.1 - Custom fonts
- `url_launcher`: ^6.3.0 - Launch external URLs for OAuth
- `cupertino_icons`: ^1.0.8 - iOS style icons

## 🚀 Installation & Setup

### Prerequisites
- Flutter SDK 3.11.5 or higher
- Dart 3.11.5 or higher
- A device or emulator to run the app

### Steps

1. **Clone and navigate to frontend**:
   ```bash
   cd spotify
   ```

2. **Install dependencies**:
   ```bash
   flutter pub get
   ```

3. **Update backend URL**:
   Edit `lib/service/api_service.dart` and update the API base URL:
   ```dart
   const String baseUrl = 'http://your-backend-url:8000';
   ```

4. **Run the app**:
   ```bash
   # For iOS
   flutter run -d iphone

   # For Android
   flutter run -d android

   # For Web
   flutter run -d web

   # For Windows
   flutter run -d windows

   # For Linux
   flutter run -d linux

   # For macOS
   flutter run -d macos
   ```

## 📂 Project Structure

```
lib/
├── main.dart              # App entry point
├── screens/
│   └── home_screen.dart   # Main user interface
└── service/
    └── api_service.dart   # API communication
```

## 🎯 Features

- **Spotify Integration**: Authenticate with Spotify account
- **Mood Selection**: Choose your current mood
- **Activity Selection**: Select your activity type
- **Duration Control**: Specify desired playlist length
- **Playlist Preview**: View and create playlists

## 🔐 Authentication Flow

1. User launches app
2. App redirects to Spotify login
3. User authorizes the application
4. App receives access token
5. Token is used for subsequent API calls

## 🏗️ Building for Production

### Android
```bash
flutter build apk --release
# or for app bundle:
flutter build appbundle --release
```

### iOS
```bash
flutter build ipa --release
```

### Web
```bash
flutter build web --release
```

### Windows
```bash
flutter build windows --release
```

### Linux
```bash
flutter build linux --release
```

### macOS
```bash
flutter build macos --release
```

## 📝 Code Style

- Follow Dart style guidelines
- Use meaningful variable names
- Add comments for complex logic
- Maintain consistent indentation (2 spaces)

## 🧪 Testing

Run tests with:
```bash
flutter test
```

## 🐛 Troubleshooting

### Issue: API connection fails
- Ensure backend server is running
- Check API_SERVICE baseUrl matches your backend URL
- Verify network connectivity

### Issue: Spotify authentication fails
- Verify Spotify Developer credentials
- Check redirect URI configuration in Spotify Dashboard
- Ensure app has internet permissions (Android/iOS)

### Issue: Lints/Warnings
Run analysis:
```bash
flutter analyze
```

## 📚 Useful Commands

```bash
# Get dependencies
flutter pub get

# Upgrade dependencies
flutter pub upgrade

# Clean build artifacts
flutter clean

# Format code
dart format lib/

# Run analysis
flutter analyze

# Build runner
flutter pub run build_runner build
```

## 🔗 Resources

- [Flutter Documentation](https://flutter.dev/docs)
- [Dart Documentation](https://dart.dev/guides)
- [Flutter Best Practices](https://flutter.dev/docs/testing/best-practices)
- [HTTP Package Documentation](https://pub.dev/packages/http)

## 📞 Support

For issues or questions, please create an issue in the repository.
