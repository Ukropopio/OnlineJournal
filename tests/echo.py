from fastapi import HTTPException, status

list2 = {1:"sdasd",2:"sdasdt"}


dict1 = {value:key for key, value in list2.items()}

list1 = [45, 22, 14, 65, 97, 72]

a = ["FizzBuzz" if i % 15 == 0 else "Fizz" if i % 3 == 0  else "Buzz" if i % 5 == 0  else i for i in list1];






"""import asyncio
import aiohttp

urls = ['https://www.google.com', 'https://www.python.org']

async def call_url(session, url):
    print(f'Run {url}')
    async with session.get(url) as response:
        data = await response.text()
        print(f'{url}: {len(data)} bytes')
        return data

async def main(urls):
    async with aiohttp.ClientSession() as session:
        tasks = [call_url(session, url) for url in urls]
        results = await asyncio.gather(*tasks)
        return results

asyncio.run(main(urls))"""