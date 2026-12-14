"""Master original WAV takes in media/ to pitch-preserving 1.1x narration."""
import subprocess
import imageio_ffmpeg

filters = ','.join([
    'highpass=f=62',
    'equalizer=f=270:t=q:w=1.2:g=-0.6',
    'equalizer=f=3200:t=q:w=1:g=0.8',
    'acompressor=threshold=0.18:ratio=1.5:attack=14:release=130:makeup=1.1',
    'atempo=1.1',
])
for i in range(7):
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-loglevel', 'error', '-y',
                    '-i', f'media/v3/{i}.wav', '-af', filters, '-ar', '48000',
                    '-sample_fmt', 's16', f'{i}.flac'], check=True)
