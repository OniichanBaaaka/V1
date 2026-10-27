"""Small offline reference catalogue; no book downloads or tokenization at runtime."""
from functools import lru_cache
import json,sys
from pathlib import Path

from i18n import get_language, tr, LANG_VI, LANG_EN

@lru_cache(maxsize=1)
def catalog():
    root=Path(sys.executable).resolve().parent/'app' if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
    return json.loads((root/'book_catalog.json').read_text(encoding='utf-8'))

def analogy(total,index=0):
    book=catalog()['books'][index%len(catalog()['books'])]
    books=max(0,total)/book['tokens'];quantity=f'{books:,.1f}' if books<100 else f'{books:,.0f}'
    lang=get_language()
    title=book['title']
    if lang==LANG_VI:
        vt=tr(title)
        sentence=f'Lượng Token tích lũy của bạn tương đương khoảng {quantity} cuốn 《{vt}》.'
        estimate=f'Bản tiếng Anh mỗi cuốn khoảng {book["tokens"]:,} Token · Ước tính nguyên tác'
    elif lang==LANG_EN:
        et=book.get('originalTitle', title)
        sentence=f'Your cumulative token usage is equivalent to approx. {quantity} copies of "{et}".'
        estimate=f'English edition ~{book["tokens"]:,} Tokens/copy · Original estimate'
    else:
        sentence=f'你的累计 Token 用量相当于约 {quantity} 本《{title}》。'
        estimate=f'英文版每本约 {book["tokens"]:,} Token · 原文估算'
    return dict(book=book,quantity=quantity,sentence=sentence,estimate=estimate)
