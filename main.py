from dotenv import load_dotenv
import os
import base64
from requests import post, get
import json
import matplotlib.pyplot as plt
import numpy as np

load_dotenv()

client_id = os.getenv("CLIENT_ID")
client_secret = os.getenv("CLIENT_SECRET")


def get_token():
    auth_string = client_id + ":" + client_secret
    auth_bytes = auth_string.encode("utf-8")
    auth_base64 = str(base64.b64encode(auth_bytes), "utf-8")

    url = "https://accounts.spotify.com/api/token"
    headers = {
        "Authorization": "Basic " + auth_base64,
        "Content-Type": "application/x-www-form-urlencoded"
    }
    data = {"grant_type": "client_credentials"}
    result = post(url, headers=headers, data=data)
    json_result = json.loads(result.content)
    token = json_result["access_token"]
    return token


def get_auth_header(token):
    return {"Authorization": "Bearer " + token}


def search_for_artist(token, artist_name):
    url = "https://api.spotify.com/v1/search"
    headers = get_auth_header(token)
    query = f"q={artist_name}&type=artist&limit=1"

    query_url = url + "?" + query
    result = get(query_url, headers=headers)
    json_result = json.loads(result.content)["artists"]["items"]
    if len(json_result) == 0:
        print("No artist with this name exists....")
        return None
    
    return json_result[0]


def get_artist_details(token, artist_id):
    """Get detailed artist information"""
    url = f"https://api.spotify.com/v1/artists/{artist_id}"
    headers = get_auth_header(token)
    result = get(url, headers=headers)
    return json.loads(result.content)


def get_songs_by_artist(token, artist_id):
    url = f"https://api.spotify.com/v1/artists/{artist_id}/top-tracks?country=US"
    headers = get_auth_header(token)
    result = get(url, headers=headers)
    json_result = json.loads(result.content)["tracks"]
    return json_result


def get_artist_albums(token, artist_id):
    """Get artist's albums"""
    url = f"https://api.spotify.com/v1/artists/{artist_id}/albums"
    headers = get_auth_header(token)
    params = {"limit": 20, "include_groups": "album,single"}
    result = get(url, headers=headers, params=params)
    return json.loads(result.content)["items"]


def analyze_artist(token, artist_name):
    """Analyze artist's music and popularity"""
    print(f"\n🎵 Analyzing {artist_name}...")
    
    # Get artist
    artist = search_for_artist(token, artist_name)
    if not artist:
        return None
    
    artist_details = get_artist_details(token, artist["id"])
    
    # Get top tracks
    songs = get_songs_by_artist(token, artist["id"])
    
    # Get albums
    albums = get_artist_albums(token, artist["id"])
    
    # Analyze track data
    track_data = []
    total_popularity = 0
    total_duration = 0
    explicit_count = 0
    
    print(f"\n📊 Top Tracks Analysis:")
    for i, song in enumerate(songs):
        duration_min = song["duration_ms"] / 1000 / 60
        popularity = song["popularity"]
        explicit = song["explicit"]
        
        track_data.append({
            "name": song["name"],
            "popularity": popularity,
            "duration_ms": song["duration_ms"],
            "duration_min": duration_min,
            "explicit": explicit,
            "album": song["album"]["name"],
            "release_date": song["album"]["release_date"]
        })
        
        total_popularity += popularity
        total_duration += song["duration_ms"]
        if explicit:
            explicit_count += 1
        
        print(f"{i+1}. {song['name']}")
        print(f"   Popularity: {popularity}/100 | Duration: {duration_min:.2f} min | Explicit: {explicit}")
    
    analysis = {
        "artist_name": artist_name,
        "artist_details": artist_details,
        "track_data": track_data,
        "albums": albums,
        "stats": {
            "avg_popularity": total_popularity / len(songs) if songs else 0,
            "avg_duration_min": (total_duration / len(songs) / 1000 / 60) if songs else 0,
            "explicit_percentage": (explicit_count / len(songs) * 100) if songs else 0,
            "total_tracks_analyzed": len(songs),
            "genres": artist_details.get("genres", []),
            "followers": artist_details.get("followers", {}).get("total", 0),
            "popularity": artist_details.get("popularity", 0)
        }
    }
    
    return analysis


def visualize_artist_analysis(analysis):
    """Create visualizations of the artist analysis"""
    artist_name = analysis["artist_name"]
    track_data = analysis["track_data"]
    stats = analysis["stats"]
    
    fig = plt.figure(figsize=(16, 10))
    gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)
    
    fig.suptitle(f'Artist Analysis: {artist_name}', fontsize=18, fontweight='bold')
    
    # 1. Track Popularity Distribution
    ax1 = fig.add_subplot(gs[0, 0])
    popularities = [t["popularity"] for t in track_data]
    ax1.barh(range(len(track_data)), popularities, color='#1DB954')
    ax1.set_yticks(range(len(track_data)))
    ax1.set_yticklabels([t["name"][:20] + "..." if len(t["name"]) > 20 else t["name"] 
                         for t in track_data], fontsize=8)
    ax1.set_xlabel('Popularity Score')
    ax1.set_title('Track Popularity')
    ax1.set_xlim(0, 100)
    
    # 2. Duration Distribution
    ax2 = fig.add_subplot(gs[0, 1])
    durations = [t["duration_min"] for t in track_data]
    ax2.hist(durations, bins=8, color='#1DB954', alpha=0.7, edgecolor='black')
    ax2.axvline(stats["avg_duration_min"], color='red', linestyle='--', 
                label=f'Avg: {stats["avg_duration_min"]:.2f} min')
    ax2.set_xlabel('Duration (minutes)')
    ax2.set_ylabel('Number of Tracks')
    ax2.set_title('Track Duration Distribution')
    ax2.legend()
    
    # 3. Content Rating
    ax3 = fig.add_subplot(gs[0, 2])
    explicit_count = sum(1 for t in track_data if t["explicit"])
    clean_count = len(track_data) - explicit_count
    ax3.pie([clean_count, explicit_count], 
            labels=['Clean', 'Explicit'],
            autopct='%1.1f%%',
            colors=['#4ECDC4', '#FF6B6B'],
            startangle=90)
    ax3.set_title('Content Rating')
    
    # 4. Key Statistics
    ax4 = fig.add_subplot(gs[1, :])
    ax4.axis('off')
    
    stats_text = f"""
    ARTIST STATISTICS
    
    Artist Name: {artist_name}
    Popularity Score: {stats["popularity"]}/100
    Total Followers: {stats["followers"]:,}
    Genres: {", ".join(stats["genres"][:5]) if stats["genres"] else "N/A"}
    
    TOP TRACKS ANALYSIS
    
    Average Popularity: {stats["avg_popularity"]:.1f}/100
    Average Track Duration: {stats["avg_duration_min"]:.2f} minutes
    Explicit Content: {stats["explicit_percentage"]:.1f}%
    Total Tracks Analyzed: {stats["total_tracks_analyzed"]}
    """
    
    ax4.text(0.1, 0.5, stats_text, fontsize=12, family='monospace',
             verticalalignment='center', bbox=dict(boxstyle='round', 
             facecolor='wheat', alpha=0.3))
    
    # 5. Popularity Trend
    ax5 = fig.add_subplot(gs[2, :2])
    track_names_short = [f"T{i+1}" for i in range(len(track_data))]
    ax5.plot(track_names_short, popularities, marker='o', linewidth=2, 
             markersize=8, color='#1DB954')
    ax5.fill_between(range(len(track_data)), popularities, alpha=0.3, color='#1DB954')
    ax5.set_xlabel('Track Ranking')
    ax5.set_ylabel('Popularity Score')
    ax5.set_title('Popularity Across Top Tracks')
    ax5.grid(True, alpha=0.3)
    ax5.set_ylim(0, 100)
    
    # 6. Album Release Timeline
    ax6 = fig.add_subplot(gs[2, 2])
    albums = analysis["albums"][:10]  # Top 10 albums
    album_names = [a["name"][:15] + "..." if len(a["name"]) > 15 else a["name"] 
                   for a in albums]
    album_tracks = [a["total_tracks"] for a in albums]
    
    ax6.barh(range(len(albums)), album_tracks, color='#FF6B6B')
    ax6.set_yticks(range(len(albums)))
    ax6.set_yticklabels(album_names, fontsize=8)
    ax6.set_xlabel('Track Count')
    ax6.set_title('Recent Albums/Singles')
    
    plt.savefig(f'{artist_name.replace(" ", "_")}_analysis.png', 
                dpi=300, bbox_inches='tight')
    print(f"\n💾 Visualization saved as '{artist_name.replace(' ', '_')}_analysis.png'")
    plt.show()


def compare_artists(token, artist_names):
    """Compare multiple artists"""
    all_analyses = {}
    
    for artist_name in artist_names:
        analysis = analyze_artist(token, artist_name)
        if analysis:
            all_analyses[artist_name] = analysis
    
    # Create comparison visualization
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
    fig.suptitle('Artist Comparison', fontsize=16, fontweight='bold')
    
    artists = list(all_analyses.keys())
    
    # 1. Popularity Comparison
    artist_popularity = [all_analyses[a]["stats"]["popularity"] for a in artists]
    avg_track_popularity = [all_analyses[a]["stats"]["avg_popularity"] for a in artists]
    
    x = np.arange(len(artists))
    width = 0.35
    
    ax1.bar(x - width/2, artist_popularity, width, label='Artist Popularity', color='#1DB954')
    ax1.bar(x + width/2, avg_track_popularity, width, label='Avg Track Popularity', color='#4ECDC4')
    ax1.set_ylabel('Popularity Score')
    ax1.set_title('Popularity Comparison')
    ax1.set_xticks(x)
    ax1.set_xticklabels(artists, rotation=45, ha='right')
    ax1.legend()
    ax1.set_ylim(0, 100)
    ax1.grid(True, alpha=0.3, axis='y')
    
    # 2. Followers Comparison
    followers = [all_analyses[a]["stats"]["followers"] for a in artists]
    ax2.bar(artists, followers, color='#FF6B6B')
    ax2.set_ylabel('Followers')
    ax2.set_title('Total Followers')
    ax2.set_xticklabels(artists, rotation=45, ha='right')
    ax2.ticklabel_format(style='plain', axis='y')
    
    # Add value labels
    for i, v in enumerate(followers):
        ax2.text(i, v, f'{v:,.0f}', ha='center', va='bottom')
    
    # 3. Average Track Duration
    durations = [all_analyses[a]["stats"]["avg_duration_min"] for a in artists]
    ax3.bar(artists, durations, color='#95E1D3')
    ax3.set_ylabel('Duration (minutes)')
    ax3.set_title('Average Track Duration')
    ax3.set_xticklabels(artists, rotation=45, ha='right')
    
    for i, v in enumerate(durations):
        ax3.text(i, v, f'{v:.2f}', ha='center', va='bottom')
    
    # 4. Explicit Content Percentage
    explicit_pcts = [all_analyses[a]["stats"]["explicit_percentage"] for a in artists]
    bars = ax4.bar(artists, explicit_pcts, color='#FFB6B9')
    ax4.set_ylabel('Percentage (%)')
    ax4.set_title('Explicit Content')
    ax4.set_xticklabels(artists, rotation=45, ha='right')
    ax4.set_ylim(0, 100)
    
    for i, v in enumerate(explicit_pcts):
        ax4.text(i, v, f'{v:.1f}%', ha='center', va='bottom')
    
    plt.tight_layout()
    plt.savefig('artist_comparison.png', dpi=300, bbox_inches='tight')
    print(f"\n💾 Comparison saved as 'artist_comparison.png'")
    plt.show()


# Main execution
if __name__ == "__main__":
    token = get_token()
    
    print("=" * 70)
    print("🎵 SPOTIFY ARTIST ANALYZER 🎵".center(70))
    print("=" * 70)
    
    while True:
        print("\n📋 MENU:")
        print("1. Analyze a single artist")
        print("2. Compare multiple artists")
        print("3. Exit")
        
        choice = input("\nEnter your choice (1-3): ").strip()
        
        if choice == "1":
            print("\n" + "-" * 70)
            artist_name = input("🎤 Enter artist name: ").strip()
            
            if artist_name:
                analysis = analyze_artist(token, artist_name)
                
                if analysis:
                    visualize_artist_analysis(analysis)
                    print("\n✅ Analysis complete!")
                else:
                    print("❌ Could not find that artist. Please try again.")
            else:
                print("❌ Artist name cannot be empty.")
        
        elif choice == "2":
            print("\n" + "-" * 70)
            print("Enter artist names (comma-separated)")
            print("Example: Drake, Taylor Swift, The Weeknd")
            artists_input = input("\n🎤 Artists: ").strip()
            
            if artists_input:
                # Split by comma and clean up whitespace
                artists_to_compare = [name.strip() for name in artists_input.split(",") if name.strip()]
                
                if len(artists_to_compare) < 2:
                    print("❌ Please enter at least 2 artists to compare.")
                elif len(artists_to_compare) > 5:
                    print("⚠️  Comparing more than 5 artists may be slow. Limiting to first 5...")
                    artists_to_compare = artists_to_compare[:5]
                    compare_artists(token, artists_to_compare)
                else:
                    compare_artists(token, artists_to_compare)
                    print("\n✅ Comparison complete!")
            else:
                print("❌ Input cannot be empty.")
        
        elif choice == "3":
            print("\n👋 Thanks for using Spotify Artist Analyzer!")
            print("=" * 70)
            break
        
        else:
            print("❌ Invalid choice. Please enter 1, 2, or 3.")
        
        # Ask if user wants to continue
        if choice in ["1", "2"]:
            print("\n" + "-" * 70)