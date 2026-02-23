from django.http import JsonResponse

from user.services import autocomplete_suggestions, POPULAR_SEARCHES


def destination_autocomplete(request):
    query = request.GET.get('q', '').strip()
    suggestions = autocomplete_suggestions(query)
    return JsonResponse({'suggestions': suggestions, 'popular': POPULAR_SEARCHES[:8]})
