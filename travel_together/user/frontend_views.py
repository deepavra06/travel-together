from urllib.parse import quote_plus
import re

from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from user.models import DestinationGuide, DestinationSuggestion
from user.services import (
    POPULAR_SEARCHES,
    resolve_destination_search,
    build_dynamic_destination,
    build_destination_context,
)


def destination_search(request):
    query = request.GET.get('q', '').strip()
    result = resolve_destination_search(query)
    mode = result.get('mode')

    if mode in {'exact', 'single'}:
        return redirect('destination_detail', guide_id=result['guide'].id)

    if mode == 'multiple':
        matches = [
            {
                'name': item.name,
                'country': item.country,
                'cover_image': item.cover_image,
                'url': reverse('destination_detail', args=[item.id]),
                'is_dynamic': item.is_dynamic,
            }
            for item in result['matches']
        ]
        return render(request, 'user/search_results.html', {
            'query': result['query'],
            'is_continent': False,
            'matches': matches,
        })

    if mode == 'continent':
        cards = []
        for item in result['matches']:
            if item['guide_id']:
                url = reverse('destination_detail', args=[item['guide_id']])
            else:
                url = f"{reverse('dynamic_destination')}?q={quote_plus(item['name'])}"
            cards.append({
                'name': item['name'],
                'country': item['country'],
                'cover_image': item['cover_image'],
                'url': url,
                'is_dynamic': item['is_dynamic'],
            })

        return render(request, 'user/search_results.html', {
            'query': result['query'],
            'is_continent': True,
            'continent_name': result['continent_name'],
            'matches': cards,
        })

    if mode == 'empty':
        return render(request, 'user/no_result.html', {
            'searched_query': query,
            'popular_searches': POPULAR_SEARCHES,
            'error_message': 'Type a destination to begin your search.',
        })

    return redirect(f"{reverse('dynamic_destination')}?q={quote_plus(query)}")


@require_http_methods(["POST"])
def suggest_destination(request):
    destination_name = request.POST.get('destination_name', '').strip()
    notes = request.POST.get('notes', '').strip()
    contact_email = request.POST.get('contact_email', '').strip()

    if not destination_name:
        messages.error(request, "Please enter a destination name.")
        return redirect('home')

    normalized = re.sub(r'\s+', ' ', destination_name.lower()).strip()[:120]

    existing = DestinationGuide.objects.filter(name__iexact=destination_name).first()
    if existing:
        return redirect('destination_detail', guide_id=existing.id)

    suggestion, created = DestinationSuggestion.objects.get_or_create(
        normalized_name=normalized,
        status='new',
        defaults={
            'name': destination_name[:120],
            'requested_by': request.user if request.user.is_authenticated else None,
            'contact_email': contact_email,
            'notes': notes[:300],
        }
    )

    if not created and request.user.is_authenticated and suggestion.requested_by is None:
        suggestion.requested_by = request.user
        suggestion.save(update_fields=['requested_by'])

    messages.success(request, f"Thanks! '{destination_name}' has been added to our guide suggestion list.")
    return redirect(f"{reverse('destination_search')}?q={quote_plus(destination_name)}")


def destination_detail(request, guide_id):
    destination = get_object_or_404(DestinationGuide, id=guide_id)
    context = build_destination_context(destination)
    return render(request, 'user/destination_detail.html', context)


def dynamic_destination(request):
    query = request.GET.get('q', '').strip()
    if not query:
        return render(request, 'user/no_result.html', {
            'searched_query': query,
            'popular_searches': POPULAR_SEARCHES,
            'error_message': 'No destination query provided.',
        })

    try:
        guide = build_dynamic_destination(query)
        return redirect('destination_detail', guide_id=guide.id)
    except Exception:
        return render(request, 'user/no_result.html', {
            'searched_query': query,
            'popular_searches': POPULAR_SEARCHES,
            'error_message': 'We could not fetch destination data right now. Please try another query.',
        })


def no_result(request):
    query = request.GET.get('q', '').strip()
    return render(request, 'user/no_result.html', {
        'searched_query': query,
        'popular_searches': POPULAR_SEARCHES,
        'error_message': 'No matching destination found yet. Try another place or suggest one.',
    })
