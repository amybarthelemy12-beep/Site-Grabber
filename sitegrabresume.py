import os
import csv
import json
import time
import traceback
import requests

from datetime import datetime
from urllib.parse import urljoin, urlparse, urldefrag
from bs4 import BeautifulSoup


print("=" * 60)
print("              SITE GRABBER RESUME EDITION")
print("=" * 60)


URL = input("\nWebsite URL: ").strip()

FOLDER = input(
    "Output folder name (existing folders resume): "
).strip()


print("""
Download options:

1 - Everything
2 - PDFs only
3 - ZIPs only
4 - Documents
5 - Custom extensions
""")


choice = input("Choice: ").strip()


extensions = None

if choice == "2":
    extensions = [".pdf"]

elif choice == "3":
    extensions = [".zip"]

elif choice == "4":
    extensions = [
        ".pdf",
        ".doc",
        ".docx",
        ".xls",
        ".xlsx",
        ".ppt",
        ".pptx"
    ]

elif choice == "5":
    extensions = [
        "." + x.strip().lower()
        for x in input(
            "Extensions separated by commas: "
        ).split(",")
    ]


MAX_PAGES = int(
    input(
        "\nMaximum pages (10000 recommended): "
    )
)

DELAY = float(
    input(
        "Delay seconds: "
    )
)


# -----------------------------
# FOLDER
# -----------------------------

try:
    os.makedirs(
        FOLDER,
        exist_ok=True
    )

except PermissionError:

    print(
        "\nERROR: Windows denied access to:",
        os.path.abspath(FOLDER)
    )

    input(
        "\nPress ENTER to close..."
    )

    raise SystemExit



VISITED_FILE = os.path.join(
    FOLDER,
    "visited.json"
)

QUEUE_FILE = os.path.join(
    FOLDER,
    "queue.json"
)

CSV_FILE = os.path.join(
    FOLDER,
    "index.csv"
)

TXT_FILE = os.path.join(
    FOLDER,
    "index.txt"
)



# -----------------------------
# RESUME STATE
# -----------------------------


if os.path.exists(VISITED_FILE):

    with open(
        VISITED_FILE,
        "r",
        encoding="utf-8"
    ) as f:
        visited = set(
            json.load(f)
        )

else:
    visited = set()



if os.path.exists(QUEUE_FILE):

    with open(
        QUEUE_FILE,
        "r",
        encoding="utf-8"
    ) as f:
        queue = json.load(f)

else:
    queue = [URL]



if not os.path.exists(CSV_FILE):

    with open(
        CSV_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as f:

        writer = csv.writer(f)

        writer.writerow(
            [
                "timestamp",
                "status",
                "url",
                "file"
            ]
        )



def log(status, url, file=""):

    timestamp = datetime.now().isoformat()

    with open(
        CSV_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as f:

        csv.writer(f).writerow(
            [
                timestamp,
                status,
                url,
                file
            ]
        )


    with open(
        TXT_FILE,
        "a",
        encoding="utf-8"
    ) as f:

        f.write(
            f"{timestamp} | {status} | {url} | {file}\n"
        )



def save_state():

    with open(
        VISITED_FILE,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            list(visited),
            f
        )


    with open(
        QUEUE_FILE,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            queue,
            f
        )



def clean(url):

    return urldefrag(url)[0]



def same_domain(url):

    return (
        urlparse(url).netloc
        ==
        urlparse(URL).netloc
    )



def filename(url):

    parsed = urlparse(url)

    name = (
        parsed.path +
        "_" +
        parsed.query
    )

    if not name:
        name = "index"


    for char in [
        "/",
        "\\",
        "?",
        "&",
        "=",
        ":"
    ]:
        name = name.replace(
            char,
            "_"
        )


    return name[-150:]



def should_download(url):

    if extensions is None:
        return True

    lower = url.lower()

    return any(
        x in lower
        for x in extensions
    )



def download(url):

    try:

        file = os.path.join(
            FOLDER,
            filename(url)
        )


        if os.path.exists(file):

            print(
                "SKIP:",
                file
            )

            log(
                "SKIPPED",
                url,
                file
            )

            return



        r = requests.get(
            url,
            timeout=30,
            headers={
                "User-Agent":
                "Mozilla/5.0"
            }
        )


        if r.status_code != 200:
            return



        with open(
            file,
            "wb"
        ) as f:

            f.write(
                r.content
            )


        print(
            "DOWNLOADED:",
            url
        )


        log(
            "DOWNLOADED",
            url,
            file
        )


    except Exception as e:

        print(
            "Download error:",
            e
        )



# -----------------------------
# CRAWL
# -----------------------------

print("\nStarting...\n")


try:

    while queue and len(visited) < MAX_PAGES:

        current = clean(
            queue.pop(0)
        )


        if current in visited:
            continue


        visited.add(
            current
        )


        print(
            f"{len(visited)}/{MAX_PAGES}",
            current
        )


        r = requests.get(
            current,
            timeout=30,
            headers={
                "User-Agent":
                "Mozilla/5.0"
            }
        )


        if should_download(current):

            download(current)



        soup = BeautifulSoup(
            r.text,
            "lxml"
        )


        for a in soup.find_all(
            "a",
            href=True
        ):

            link = clean(
                urljoin(
                    current,
                    a["href"]
                )
            )


            if (
                same_domain(link)
                and link not in visited
                and link not in queue
            ):

                queue.append(
                    link
                )


        save_state()

        time.sleep(
            DELAY
        )



except KeyboardInterrupt:

    print(
        "\nStopped manually. Saving..."
    )

    save_state()



except Exception:

    traceback.print_exc()

    save_state()



print("\nDONE")
print(
    "Visited:",
    len(visited)
)

print(
    "Remaining queue:",
    len(queue)
)

print(
    "Folder:",
    os.path.abspath(FOLDER)
)


input(
    "\nPress ENTER to close..."
)