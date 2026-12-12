import json

parts = json.load(open('cuts.json'))
accents = [line.split() for line in open('accents.txt')]
for (_,cues),words in zip(parts,accents,strict=True):
    for (_,_,caption),word in zip(cues,words,strict=True):
        assert word in caption, (word,caption)
# Keep the original last caption duration, then continue without text.
caption_end = parts[-1][0]
parts[-1][0] = next(f for f,s,_ in parts[-1][1] if s=='outro') + 18*30
reminder = 208.7
cards = {'history','duel','title','award','canada','norway','sting'}
figures = {'mini','overhead','weight','height','bike','small','child','board','large','compare','wheels','phone','screen','blunder','split','local'}
