"""Master original WAV takes in media/ to pitch-preserving 1.1x narration."""
import subprocess
import imageio_ffmpeg

filters = ','.join([
    'highpass=f=72',
    'equalizer=f=270:t=q:w=1.2:g=-1.2',
    'equalizer=f=3200:t=q:w=1:g=1.6',
    'acompressor=threshold=0.14:ratio=2:attack=9:release=100:makeup=1.25',
    'atempo=1.1',
])
for i in range(10):
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-loglevel', 'error', '-y',
                    '-i', f'media/{i}.wav', '-af', filters, '-ar', '48000',
                    '-sample_fmt', 's16', f'{i}.flac'], check=True)
