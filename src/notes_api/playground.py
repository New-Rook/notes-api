def shout(words: list[str]) -> str:
    return " ".join(words).upper()


print(shout(["hello", "world"]))


def find_title(titles: dict[str, str], note_id: str) -> str | None:
    return titles.get(note_id)


title = find_title({"n1": "Shopping"}, "n2")

if title is None:
    print("title is none")
else:
    print(title.upper())


def count(items: list[str]) -> int:
    return len(items)
