from compare import *
if __name__=='__main__':
    seed=get(R/'heldout/manifest.json')['seeds']['push'][1]
    clip=pair('push',seed,'seed','final')
    print('sealed example index 1',seed,[(clip[k]['steps'],clip[k]['passed']) for k in ['a','b']],flush=True)
    (R/'demo3.json').write_text(json.dumps(clip,separators=(',',':')))

