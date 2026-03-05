from rich.live import Live
from rich.table import Table
from rich.layout import Layout
from rich.panel import Panel
from rich.align import Align
from multiprocessing import Process, Queue
from enums import Mode
from random import randint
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
    
    def __init__(self, path:str|Path, description:str = None):
        for format in self.formats:
            if format in path.name:
                break
            raise InvalidFile
        
        _path = Path(path) if isinstance(path, Path) else path

        self.path = _path.resolve()
        self.path_str = self.path.as_posix()
        self.name = path.name
        self.id = hashlib.sha1(self.path.resolve().as_posix().encode()).hexdigest()[:16]
        self.description = description
        
        self.media: vlc.Media = None
        self.length: int = None

    def __repr__(self):
        return self.name
    
    def get_media(self) -> vlc.Media:
        "Note: The media is already parsed. Call get_length to get the length of the track"
        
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
    
    def get_name(self):
        return self.name
    
class Playlist:
    def __init__(self, name:str = "", playlist:list[Track] = [], description:str = ""):
        self.name = name
        self.playlist = [] or playlist
        self.number_of_tracks = len(self.playlist)
        self.description = description
    
    def __iter__(self, index:int):
        return self.playlist[index]
    
    def add(self, track:Track):
        self.playlist.append(track)
    
    def remove(self, index: int):
        del self.playlist[index]
    
    def get(self):
        return self.playlist

class PlayerQueue(Playlist):
    def __init__(self, playlist: Playlist):
        super().__init__(playlist=playlist)
        
        self.name = "queue"
        self.mode = Mode.SEQUENCE
        self.mode_actions = self.__init_mode_actions()
        
        self.pointer = 0
        self.max = self.number_of_tracks - 1
    
    def __init_mode_actions(self):
        result = {
            Mode.SEQUENCE: lambda value, max: value + 1 if (value + 1) <= max else -1,
            Mode.LOOP_SINGLE: lambda value, _: value,
            Mode.LOOP_ALL: lambda value, max: value + 1 if (value + 1) <= max else 0,
            Mode.SHUFFLE: lambda _, max: randint(0, max)
        }
        
        return result
    
    def set_mode(self, mode):
        self.mode = mode
        
    def current(self):
        return self.playlist[self.pointer]
    
    def next(self) -> Track:
        self.pointer = self.mode_actions[self.mode](self.pointer, self.max)
        return self.playlist[self.pointer]
    
    def select(self, index: int):
        self.pointer = index if index <= max and index >= 0 else 0
        return self.playlist[self.pointer]

class Player(Process):
    def __init__(self, io_ipc: Queue, interface_ipc: Queue):
        super().__init__()
        
        self.queue = PlayerQueue()
        self.player: vlc.MediaPlayer = vlc.MediaPlayer()
        self.io_ipc = io_ipc
        self.interface_ipc = interface_ipc
    
    def __init_context_action(self):
        result = {
            "a":
        }
    
    def run(self):
        while True:
            player_state = self.player.get_state()
            
            if player_state == vlc.State.NothingSpecial or player_state == vlc.State.Ended:
                current_track = self.queue.next()
                media = current_track.get_media()
                
                self.interface_ipc.put(("track", current_track.get_name()))
                self.interface_ipc.put(("total_time", current_track.get_length()))
                
                self.player.set_media(media)
                self.player.play()
            
            self.interface_ipc.put("current_time", self.player.get_time())
            self.interface_ipc.put("state", self.player.get_state())
            
            
                
                
            
            
            
            
class Database:
    def __init__(self, track:Track = None, folder: Path = None, track_path: Path = None):
        self.tracks: dict = {}
        self.playlists: dict[str, list[tuple]] = {}
    
    def add_track(self, track: Track = None, path:Path = None):
        if not (track or path):
            raise InvalidParameters
        
        _track = track or Track(Path)
        self.tracks[_track.get_id()] = _track
    
    def add_folder(self, folder: str):
        directory = Path(folder)
        
        files = [path for path in directory.iterdir() if path.is_file()]
        
        for path in files:
            track = Track(path)
            self.tracks[track.get_id()] = track
    
    def get_interface_data(self):
        pass

class Interface:
    def __init__(self):
        self.player_data = {
            "track": "<No track loaded>",
            "state": vlc.State.Ended,
            "current_time": "00:00",
            "total_time": "00:00"
        }
        
        self.playlist_data = {
            ""
        }
    
    def color(self, text, color):
        return f"[{color}]{text}[/{color}]"
    
    def build_layout(self, player_data: dict, pointer_data:dict, playlist_data: dict[str, list[tuple[str]]]) -> Layout:
        playlist_table = Table()
        playlist_table.add_column("Name")
        
        for name, in playlist_data["playlist"]:
            playlist_table.add_row(name)
        
        queue_table = Table()
        queue_table.add_column("Name")
        
        for name, in playlist_data["queue"]:
            queue_table.add_row(name)
        
        playback_str = "<<<(A)" + " "*3 + f"Now Playing: {self.color(player_data["track"], "green" if player_data["state"] == vlc.State.Playing else "red")}" + " "*3 + "(D)>>>" + "\n"
        
        #Align all renderables
        playlist_table = Align.center(playlist_table, vertical="center")
        queue_table = Align.center(queue_table, vertical="center")
        playback_str = Align.center(playback_str, vertical="center")
        
        #Panelize
        playlist_panel = Panel(playlist_table, title="Playlist")
        queue_panel = Panel(queue_table, title="Queue")
        playback_panel = Panel(playback_str, title="Playback")
        
        #Build Layout
        layout = Layout()
        
        layout.split_row(
            Layout(playlist_panel, name="playlist"),
            Layout(name="playback/queue")
        )
        
        layout["playback/queue"].split_column(
            Layout(playback_panel, name="playback"),
            Layout(queue_panel, name="queue")
        )
        
        return layout
    
    def run(self, input_ipc: Queue, interface_ipc: Queue):
        with Live() as live:
            while True:
                pass
        
class Manager:
    def __init__(self):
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