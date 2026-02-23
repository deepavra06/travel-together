from urllib.parse import quote, quote_plus
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
import json
import re

from django.conf import settings
from django.db.models import Q

from user.models import DestinationGuide, Attraction, ImageGallery


SEARCH_STOPWORDS = {
    'trip', 'to', 'travel', 'visiting', 'visit', 'holiday', 'vacation',
    'in', 'at', 'for', 'a', 'an', 'the', 'my', 'plan', 'plans'
}

POPULAR_SEARCHES = [
    'Goa', 'Manali', 'Paris', 'Japan', 'Europe', 'Asia', 'Bali', 'Dubai', 'Bangkok', 'Istanbul'
]

CONTINENT_POPULAR_DESTINATIONS = {
    'asia': ['Tokyo', 'Bangkok', 'Bali', 'Seoul', 'Singapore', 'Dubai'],
    'europe': ['Paris', 'Rome', 'Barcelona', 'Amsterdam', 'Prague', 'Istanbul'],
    'africa': ['Cape Town', 'Marrakech', 'Cairo', 'Zanzibar', 'Nairobi', 'Victoria Falls'],
    'americas': ['New York', 'Rio de Janeiro', 'Toronto', 'Cusco', 'Mexico City', 'San Francisco'],
    'oceania': ['Sydney', 'Melbourne', 'Auckland', 'Queenstown', 'Perth', 'Gold Coast'],
}

SOUTHERN_HEMISPHERE_HINTS = {
    'australia', 'new zealand', 'argentina', 'chile', 'south africa', 'peru',
    'brazil', 'uruguay', 'bolivia', 'fiji', 'tasmania'
}

FALLBACK_GALLERY_IMAGE = 'https://picsum.photos/1200/800?travel'
FALLBACK_ATTRACTION_IMAGE = 'https://picsum.photos/800/500?landmark'


def clean_destination_query(raw_query):
    cleaned = re.sub(r'[^a-zA-Z\s]', ' ', (raw_query or '').strip().lower())
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    tokens = [token for token in cleaned.split() if token not in SEARCH_STOPWORDS]
    return ' '.join(tokens).strip(), tokens


def _is_continent_query(cleaned_query):
    return cleaned_query in CONTINENT_POPULAR_DESTINATIONS


def _get_estimated_budget(destination_name, country):
    key = f"{destination_name} {country}".lower()
    if any(word in key for word in ['switzerland', 'norway', 'iceland', 'singapore', 'paris', 'tokyo']):
        return '$120 - $220/day'
    if any(word in key for word in ['india', 'nepal', 'thailand', 'vietnam', 'indonesia', 'bali', 'goa']):
        return '$35 - $90/day'
    return '$60 - $140/day'


def _get_best_time_hint(destination_name, country):
    key = f"{destination_name} {country}".lower()
    if any(hint in key for hint in SOUTHERN_HEMISPHERE_HINTS):
        return 'November to March (ideal season)'
    return 'October to April (ideal season)'


def _generate_default_tourist_spots(destination_name):
    return [
        f"{destination_name} City Center",
        f"{destination_name} Old Town",
        f"{destination_name} Local Market",
        f"{destination_name} Waterfront",
        f"{destination_name} Cultural Museum",
    ]


def _fetch_wikipedia_summary(destination_name):
    endpoint = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(destination_name)}"
    headers = {'User-Agent': 'TravelMate/1.0 (DestinationDiscovery)'}
    try:
        request = Request(endpoint, headers=headers)
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode('utf-8'))

        description = payload.get('extract') or payload.get('description') or ''
        thumbnail = payload.get('thumbnail', {}).get('source', '') if isinstance(payload.get('thumbnail'), dict) else ''

        return {
            'title': payload.get('title', destination_name),
            'description': description,
            'thumbnail': thumbnail,
            'country_guess': payload.get('description', ''),
            'success': bool(description),
        }
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError):
        return {
            'title': destination_name,
            'description': '',
            'thumbnail': '',
            'country_guess': '',
            'success': False,
        }


def _fetch_unsplash_images(destination_name, count=3):
    access_key = getattr(settings, 'UNSPLASH_ACCESS_KEY', '').strip()
    if not access_key:
        return [f"https://picsum.photos/seed/{quote(destination_name)}{index}/1200/800" for index in range(1, count + 1)]

    endpoint = (
        "https://api.unsplash.com/search/photos"
        f"?query={quote(destination_name + ' travel landscape')}&per_page={count}&orientation=landscape"
    )
    headers = {'Authorization': f'Client-ID {access_key}', 'Accept-Version': 'v1'}

    try:
        request = Request(endpoint, headers=headers)
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode('utf-8'))

        urls = []
        for item in payload.get('results', []) if isinstance(payload, dict) else []:
            image_url = item.get('urls', {}).get('regular')
            if image_url:
                urls.append(image_url)

        if not urls:
            return [f"https://picsum.photos/seed/{quote(destination_name)}{index}/1200/800" for index in range(1, count + 1)]

        while len(urls) < count:
            urls.append(urls[-1])
        return urls[:count]
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError):
        return [f"https://picsum.photos/seed/{quote(destination_name)}{index}/1200/800" for index in range(1, count + 1)]


def _fetch_wikipedia_attractions(destination_name, count=5):
    endpoint = (
        "https://en.wikipedia.org/w/api.php"
        f"?action=opensearch&search={quote(destination_name + ' attractions')}&limit={count}&namespace=0&format=json"
    )
    headers = {'User-Agent': 'TravelMate/1.0 (DestinationDiscovery)'}
    try:
        request = Request(endpoint, headers=headers)
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode('utf-8'))

        if not isinstance(payload, list) or len(payload) < 4:
            return []

        titles = payload[1] if isinstance(payload[1], list) else []
        descriptions = payload[2] if isinstance(payload[2], list) else []
        attractions = []

        for index, title in enumerate(titles[:count]):
            desc = descriptions[index] if index < len(descriptions) and descriptions[index] else f"Popular attraction near {destination_name}."
            attractions.append({'name': title, 'short_description': desc[:300], 'map_query': title})
        return attractions
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError):
        return []


def ensure_gallery_for_destination(destination):
    existing = list(destination.gallery_items.all().order_by('sort_order', 'id'))
    if existing:
        return existing

    urls = destination.image_gallery if isinstance(destination.image_gallery, list) and destination.image_gallery else []
    if not urls:
        urls = _fetch_unsplash_images(destination.name, count=3)

    gallery_items = []
    for index, image_url in enumerate(urls[:3]):
        safe_url = (image_url or '').strip() or FALLBACK_GALLERY_IMAGE
        gallery_items.append(
            ImageGallery.objects.create(
                destination=destination,
                image_url=safe_url,
                alt_text=f"{destination.name} view {index + 1}",
                source='Unsplash' if 'unsplash' in safe_url else 'Fallback',
                sort_order=index,
            )
        )

    if not destination.cover_image:
        destination.cover_image = gallery_items[0].image_url if gallery_items else FALLBACK_GALLERY_IMAGE

    if not isinstance(destination.image_gallery, list) or not destination.image_gallery:
        destination.image_gallery = [item.image_url for item in gallery_items]

    destination.save(update_fields=['cover_image', 'image_gallery'])
    return gallery_items


def ensure_attractions_for_destination(destination):
    existing = list(destination.attractions.all().order_by('sort_order', 'name'))
    if existing:
        return existing

    generated = []
    if isinstance(destination.tourist_spots, list) and destination.tourist_spots:
        for index, spot in enumerate(destination.tourist_spots[:5]):
            generated.append({
                'name': spot,
                'short_description': f"A highly recommended attraction in {destination.name}.",
                'map_query': f"{spot}, {destination.name}",
            })

    if not generated:
        generated = _fetch_wikipedia_attractions(destination.name, count=5)

    if not generated:
        generated = [
            {
                'name': spot,
                'short_description': f"One of the most visited spots in {destination.name}.",
                'map_query': f"{spot}, {destination.name}",
            }
            for spot in _generate_default_tourist_spots(destination.name)[:5]
        ]

    attractions = []
    for index, item in enumerate(generated[:5]):
        attr_name = (item.get('name') or '').strip()[:150]
        if not attr_name:
            continue

        attraction, _ = Attraction.objects.get_or_create(
            destination=destination,
            name=attr_name,
            defaults={
                'short_description': (item.get('short_description') or f"Popular attraction in {destination.name}.")[:300],
                'image_url': f"https://picsum.photos/seed/{quote(attr_name + destination.name)}/800/500" or FALLBACK_ATTRACTION_IMAGE,
                'map_query': (item.get('map_query') or f"{attr_name}, {destination.name}")[:300],
                'sort_order': index,
            },
        )
        attractions.append(attraction)

    if not destination.tourist_spots:
        destination.tourist_spots = [item.name for item in attractions]
        destination.save(update_fields=['tourist_spots'])

    return attractions


def build_destination_context(destination):
    gallery_items = ensure_gallery_for_destination(destination)
    attractions = ensure_attractions_for_destination(destination)

    return {
        'destination': destination,
        'gallery_items': gallery_items,
        'gallery_images': [item.image_url for item in gallery_items],
        'attractions': attractions,
        'images_missing': not bool(gallery_items),
        'attractions_missing': not bool(attractions),
        'map_query': quote_plus(f"{destination.name}, {destination.country}"),
    }


def _continent_cards(continent_key):
    cards = []
    for place in CONTINENT_POPULAR_DESTINATIONS.get(continent_key, [])[:6]:
        existing = DestinationGuide.objects.filter(name__icontains=place).order_by('name').first()
        if existing:
            cards.append({
                'name': existing.name,
                'country': existing.country,
                'cover_image': existing.cover_image,
                'guide_id': existing.id,
                'is_dynamic': False,
            })
        else:
            cards.append({
                'name': place,
                'country': continent_key.title(),
                'cover_image': f"https://picsum.photos/seed/{quote(place)}/1200/800",
                'guide_id': None,
                'is_dynamic': True,
            })
    return cards


def resolve_destination_search(query):
    if not query or not query.strip():
        return {'mode': 'empty', 'query': query, 'popular_searches': POPULAR_SEARCHES}

    cleaned_query, tokens = clean_destination_query(query)
    search_phrase = cleaned_query or query.lower().strip()

    if _is_continent_query(search_phrase):
        return {
            'mode': 'continent',
            'query': query,
            'continent_name': search_phrase.title(),
            'matches': _continent_cards(search_phrase),
        }

    query_filter = Q(name__icontains=search_phrase) | Q(country__icontains=search_phrase) | Q(description__icontains=search_phrase)
    for token in tokens:
        query_filter |= Q(name__icontains=token) | Q(country__icontains=token)

    matches = list(DestinationGuide.objects.filter(query_filter).order_by('name').distinct()[:12])

    exact = next((guide for guide in matches if guide.name.lower() == search_phrase), None)
    if exact:
        return {'mode': 'exact', 'guide': exact, 'query': query}

    if len(matches) == 1:
        return {'mode': 'single', 'guide': matches[0], 'query': query}

    if len(matches) > 1:
        return {'mode': 'multiple', 'matches': matches, 'query': query}

    return {'mode': 'dynamic_needed', 'query': query}


def build_dynamic_destination(query):
    cleaned_query, _ = clean_destination_query(query)
    destination_name = (cleaned_query or query).title()

    existing = DestinationGuide.objects.filter(name__iexact=destination_name).order_by('name').first()
    if existing:
        return existing

    wiki_data = _fetch_wikipedia_summary(destination_name)
    images = _fetch_unsplash_images(destination_name, count=3)

    description = wiki_data.get('description') or f"{destination_name} is a promising travel destination with culture, food, and memorable local experiences."
    country_guess = wiki_data.get('country_guess', '')
    country = 'Global Destination'
    if ',' in country_guess:
        country = country_guess.split(',')[-1].strip().title()
    elif country_guess:
        country = country_guess.title()

    guide, _ = DestinationGuide.objects.update_or_create(
        name=destination_name,
        country=country,
        defaults={
            'description': description,
            'best_time': _get_best_time_hint(destination_name, country),
            'avg_budget': _get_estimated_budget(destination_name, country),
            'cover_image': wiki_data.get('thumbnail') or (images[0] if images else FALLBACK_GALLERY_IMAGE),
            'tourist_spots': _generate_default_tourist_spots(destination_name),
            'image_gallery': images,
            'is_dynamic': True,
            'data_source': 'Wikipedia + Unsplash',
        }
    )

    ensure_gallery_for_destination(guide)
    ensure_attractions_for_destination(guide)
    return guide


def autocomplete_suggestions(raw_query):
    query = (raw_query or '').strip().lower()
    suggestions = []

    if query:
        db = list(
            DestinationGuide.objects.filter(
                Q(name__icontains=query) | Q(country__icontains=query)
            ).values_list('name', flat=True).distinct()[:8]
        )
        suggestions.extend(db)

        for item in POPULAR_SEARCHES:
            if query in item.lower() and item not in suggestions:
                suggestions.append(item)
    else:
        suggestions = POPULAR_SEARCHES[:8]

    return suggestions[:10]
