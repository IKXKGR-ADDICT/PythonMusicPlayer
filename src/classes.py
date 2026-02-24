from rich.live import Live
from rich.table import Table
from rich.console import Console as PreConsole
from rich.progress_bar import ProgressBar
import readchar as rc
import os
import vlc
import hashlib
from exceptions import InvalidFile, InvalidParameters, MissingMedia
from pathlib import Path
from configparser import ConfigParser

class Config:
    def __init__(self, path: str):
        self.config = ConfigParser()
        
        read_files = ConfigParser.read(path)
        if not read_files:
            raise FileNotFoundError
    
    def get(self, section:str, value:str):
        return self.config.get(section, value)

class Track:
    formats = [".mp3", ".ogg", ".wav"]
    
    def __init__(self, path:Path, description:str = None):
        for format in self.formats:
            if format in path.name:
                break
            raise InvalidFile

        self.path = path.resolve()
        self.path_str = self.path.as_posix()
        self.name = path.name
        self.id = hashlib.sha1(self.path.resolve().as_posix().encode()).hexdigest()[:16]
        self.description = description
        
        self.media: vlc.Media = None
        self.length: int = None

    
    def __repr__(self):
        return self.name
    
    def get_media(self):
        if self.media:
            return self.media
        
        self.media = vlc.Instance.media_new(self.path_str)
        self.media.parse()
        
        return self.media

    def get_length(self):
        if not self.media:
            raise MissingMedia
        
        if self.length:
            return self.length
        
        self.length = self.media.get_duration()
        
    def get_id(self):
        return self.id
    
class Playlist:
    def __init__(self, name:str, playlist:list[Track] = [], description:str = ""):
        self.name = name
        self.playlist = playlist
        self.number_of_tracks = len(self.playlist)
        self.description = description
    
    def __iter__(self, index:int):
        return self.playlist[index]

class Database:
    def __init__(self, track:Track = None, folder: Path = None, track_path: Path = None):
        self.tracks = {}
    
    def add_track(self, track: Track = None, path:Path = None):
        if not (track or path):
            raise InvalidParameters
        
        appending_track = track or Track(Path)
        self.tracks[appending_track.get_id()] = appending_track

class Interface:
    pass
        
class Manager:
    def __init__(self):
        self.console = Console()
        self.database = Database()
        self.config = Config()
        
        self.__load_database()
         
    def __load_database(self):
        directory = Path(self.config.get("general", "test_tracks_path"))
        
        files = [path.resolve() for path in directory.iterdir() if path.is_file()]
        
        for file in files:
            self.database.add_track(track=Track(file))

    def run():
        pass