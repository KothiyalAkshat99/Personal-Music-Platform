import requests
import json
import os
from dotenv import load_dotenv
import time
from src.db_connection import get_db_connection

load_dotenv()

def get_lastfm_data():
    headers = {
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3'
    }

    API_KEY = os.getenv('LAST_FM_API_KEY')
    USER_ID = os.getenv('LAST_FM_USER_ID')
    URL = f"https://ws.audioscrobbler.com/2.0/"

    all_tracks = []
    page = 1
    total_pages = None

    while True:
        params = {
            'method': 'user.getrecenttracks',
            'user': USER_ID,
            'api_key': API_KEY,
            'format': 'json',
            'page': page,
            'limit': 200
        }

        try:
            response = requests.get(URL, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()
            if 'error' in data:
                print(f"API Error: {data.get('message', 'Unknown error')}")
                return None
            # Extract tracks from this page
            recenttracks = data.get('recenttracks', {})
            tracks = recenttracks.get('track', [])
            
            # Handle case where track might be a single dict instead of list
            if isinstance(tracks, dict):
                tracks = [tracks]

            # Get pagination info from first page
            if total_pages is None:
                attr = recenttracks.get('@attr', {})
                total_pages = int(attr.get('totalPages', 1))
                total_tracks = int(attr.get('total', 0))
                print(f"Fetching {total_tracks} tracks across {total_pages} pages...")
            
            # Filter out currently playing tracks (they don't have a date)
            for track in tracks:
                if track.get('date') is not None:  # Skip tracks with nowplaying="true"
                    all_tracks.append(track)
            
            print(f"Page {page}/{total_pages} fetched ({len(all_tracks)} tracks so far)")
            
            # Check if we've fetched all pages
            if page >= total_pages:
                break
            
            page += 1
            
            # Rate limiting: 5 requests per second = 0.2 seconds between requests
            time.sleep(0.2)

        except requests.exceptions.RequestException as e:
            print(f"Error on page {page}: {e}")
            return None
    
    print(f"Successfully fetched {len(all_tracks)} tracks from Last.fm.")
    return all_tracks


def insert_tracks_into_db(tracks):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS lastfm_tracks_dump (id SERIAL PRIMARY KEY, name VARCHAR(255), artist VARCHAR(255), playcount INT)")
    for track in tracks:
        cursor.execute("INSERT INTO lastfm_tracks_dump (name, artist, playcount) VALUES (%s, %s, %s)", (track['name'], track['artist']['#text'], track['playcount']))
    conn.commit()
    cursor.close()
    conn.close()


def main():
    tracks = get_lastfm_data()
    if tracks:
        print(f"\nFirst 5 tracks:")
        for i, track in enumerate(tracks[:5], 1):
            print(f"{i}. {track['name']} by {track['artist']['#text']} (PlayCount: {track['playcount']})")



if __name__ == "__main__":
    main()