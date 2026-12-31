# Grounded MUIE Viewer

Browse the dataset one instance at a time: inputs, question and answer, and the entity, relation and event annotations with their text spans, image and video masks, and audio segments.

Requires Python 3.8+ and a recent browser. Nothing to install; it runs only on your machine.

Place this folder inside the dataset folder and run:

    python viewer/server.py

If it is elsewhere, point it to the data:

    python server.py --data /path/to/dataset

The media archives can stay zipped. The first run builds an index, which is then cached in `cache/`.
