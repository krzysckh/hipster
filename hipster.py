# -*- python-indent-offset: 2 -*-

import json
from pprint import pp
from pathlib import Path
import time
from functools import reduce

import sys
import os

import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
import pylast

cfg = {}
with open("cfg.json") as f:
  cfg = json.load(f)

def get_id(s: str) -> str:
  return s.split('/')[-1]

def get_playlist_items(sp, ident):
  A = []
  offset = 0
  while True:
    r = sp.playlist_items(ident, offset=offset)

    if len(r['items']) == 0:
      break

    # pp(r['items'])

    A += r['items']
    offset += len(r['items'])
  return A

def download():
  net = pylast.LibreFMNetwork(
      api_key=cfg['libre.fm']['api_key'],
      api_secret=cfg['libre.fm']['secret']
  )
  net.enable_caching(file_path="cache")

  for person, lst in cfg['playlists'].items():
    sp = spotipy.Spotify(
      auth_manager=SpotifyClientCredentials(
        client_id=cfg['spotify']['client_id'],
        client_secret=cfg['spotify']['client_secret']))
    for url in lst:
      ident = get_id(url)
      if not Path('data').is_dir():
        Path('data').mkdir()
      if Path(f'data/{ident}.json').exists():
        print(f'skipping {ident} because it (data/{ident}.json) already exists')
        continue

      pl = get_playlist_items(sp, ident)

      A = []

      for it in pl:
        if it['item'] is None:
          continue
        yr = it['item']['album']['release_date']
        href = ""
        if 'spotify' not in it['item']['external_urls']:
          print('lol')
          pp(it['item']['external_urls'])
          continue
        else:
          href = it['item']['external_urls']['spotify']
        # pp(href)
        ok = 0
        sleep = 0
        plc = 0
        author = list(map(lambda x: x['name'], it['item']['album']['artists']))[0]
        name = it['item']['name']
        print(f'{author} - {name}')
        while not ok:
          try:
            plc = net.get_track(author, name).get_playcount()
            pp(plc)
            ok = 1
          except Exception as e:
            if 'Invalid resource' in str(e):
              ok = 1
            pass
          print(f'[{sleep}]')
          time.sleep(sleep)
          sleep += 1
        A.append({'author': author, 'title': name, 'playcount': plc, 'url': href, 'year': yr})

      with open(f'data/{ident}.json', 'w') as f:
        json.dump({"author": person, "list": A}, f)
      print(f'(ok {ident})')

def get_pop(lst):
  M = max(list(map(lambda x: x['playcount'], lst)))
  L = []
  for it in lst:
    it['popularity'] = it['playcount']/M
    L.append(it)
  return sorted(L, key=lambda v: v['popularity'], reverse=True)

# def make_card_front(card) -> str:
#   return "\\drawcardsrecto[corners=false,trame=false,backgroundColor=" + cfg['colors'][card['author']] + "]{\\qrcode{" + get_id(card['ob']['url']) + "}}"

CARD_UID = cfg['uid_start']
def make_card_front(card) -> str:
  global CARD_UID
  url = card['ob']['url']
  return f"""
\\Card[
  uid=f{CARD_UID},
  south east content=\\texttt{{f{CARD_UID}}},
  south west content={card['author']},
  background colour={cfg['colors'][card['author']]}!10,
  frame colour={cfg['colors'][card['author']]},
  title colour={cfg['colors'][card['author']]}!5,
]{{hi$^{{p}}$ster!}}{{
  \\Unfuck{{\\qrcode[height=4cm]{{{url}}}}}
}}
  """

def make_card_back(card) -> str:
  global CARD_UID
  return f"""
\\Card[
  uid=b{CARD_UID},
  south east content=\\texttt{{b{CARD_UID}}},
  south west content={card['author']},
  background colour={cfg['colors'][card['author']]}!10,
  frame colour={cfg['colors'][card['author']]},
  title colour={cfg['colors'][card['author']]}!5,
]{{{card['ob']['year'].split('-')[0]}}}{{
  \\Unfuck{{%
  {{\\Large\\centering\\sffamily {card['ob']['title']} \\endgraf}}
  {{\\large\\textit{{{card['ob']['author']}}} }}
  }}
}}
  """

def gen():
  template = ""
  with open('template.tex') as f:
    template = f.read()
  plists = list(map(get_id, reduce(lambda x, y: x + y, [v for k, v in cfg['playlists'].items()], [])))

  C = []

  for pl in plists:
    data = {}
    with open(f'data/{pl}.json') as f:
      data = json.load(f)

    lst = get_pop(data['list'])

    with open(f'data/{pl}-pop.csv', 'w') as f:
      f.write(f'Autor\tTytuł\tPopularność (0.0-1.0)\n')
      for it in lst:
        f.write(f'{it["author"]}\t{it["title"]}\t{it["popularity"]}\n')

    rep = ['&', '_']
    for it in lst[0:cfg['per_playlist']]:
      for c in rep:
        it['author'] = it['author'].replace(c, f'\\{c}')
        it['title'] = it['title'].replace(c, f'\\{c}')
      # pp(it)
      C.append({'author': data['author'], 'ob': it})


  # generate every card in HERE1
  S = ""
  global CARD_UID
  for c in C:
    S += make_card_front(c)
    S += make_card_back(c)
    CARD_UID += 1

  for c in C:
    S += '\n'

  template = template.replace('%%HERE1%%', S)
  # print every card in document (HERE2)

  S = ""
  i = cfg['uid_start']
  while i < CARD_UID:
    S += f"""\\begin{{center}}
      \\adjustbox{{width=6cm}}{{\\ShowCard[f{i+0}]}} \\hspace{{0.75cm}}
      \\adjustbox{{width=6cm}}{{\\ShowCard[f{i+1}]}} \\hspace{{0.75cm}}
      \\adjustbox{{width=6cm}}{{\\ShowCard[f{i+2}]}}
      \\end{{center}}
      """
    i += 3

  S += "\\newpage"
  i = cfg['uid_start']
  while i < CARD_UID:
    S += f"""\\begin{{center}}
      \\adjustbox{{width=6cm}}{{\\ShowCard[b{i+2}]}} \\hspace{{0.75cm}}
      \\adjustbox{{width=6cm}}{{\\ShowCard[b{i+1}]}} \\hspace{{0.75cm}}
      \\adjustbox{{width=6cm}}{{\\ShowCard[b{i+0}]}}
      \\end{{center}}
      """
    i += 3

  template = template.replace('%%HERE2%%', S)
  return template

def usage():
  print(f'{sys.argv[0]} download|generate')
  sys.exit(42)

def main():
  if len(sys.argv) < 2:
    usage()
  elif sys.argv[1] == 'download':
    download()
  elif sys.argv[1] == 'generate':
    with open('hipster.tex', 'w') as f:
      f.write(gen())
    p = Path("hipster.aux")
    if p.exists():
      p.unlink()
    os.execlp('pdflatex', 'pdflatex', 'hipster.tex')
  else:
    usage()

if __name__ == '__main__':
  main()
