import asyncio
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

DOMAIN = os.getenv("SITE_DOMAIN", "https://basecamp.kr")


async def generate():
    from database import async_session, init_db
    from sqlalchemy import select
    from models import Pub

    await init_db()

    async with async_session() as session:
        result = await session.execute(
            select(Pub).where(Pub.is_active == True)
        )
        pubs = result.scalars().all()

    urls = [
        f"""    <url>
        <loc>{DOMAIN}/</loc>
        <changefreq>weekly</changefreq>
        <priority>1.0</priority>
    </url>""",
        f"""    <url>
        <loc>{DOMAIN}/legal/privacy</loc>
        <changefreq>monthly</changefreq>
        <priority>0.3</priority>
    </url>""",
        f"""    <url>
        <loc>{DOMAIN}/legal/terms</loc>
        <changefreq>monthly</changefreq>
        <priority>0.3</priority>
    </url>""",
    ]

    for pub in pubs:
        lastmod = pub.updated_at.strftime("%Y-%m-%d") if pub.updated_at else datetime.now().strftime("%Y-%m-%d")
        urls.append(f"""    <url>
        <loc>{DOMAIN}/pub/{pub.pub_id}</loc>
        <lastmod>{lastmod}</lastmod>
        <changefreq>weekly</changefreq>
        <priority>0.7</priority>
    </url>""")

    sitemap = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{chr(10).join(urls)}
</urlset>"""

    with open("static/sitemap.xml", "w", encoding="utf-8") as f:
        f.write(sitemap)

    print(f"sitemap.xml 생성 완료: {len(pubs)}개 매장 URL 포함")


if __name__ == "__main__":
    asyncio.run(generate())
