"""Metadata client safeguards; no real authentication or satellite fixture data."""
from unittest.mock import Mock
import pytest
import requests
from scripts.check_sentinel1_catalog import ProviderError, post_json, search_catalog


def test_provider_errors_never_include_response_or_credentials():
    session = Mock()
    session.post.return_value.status_code = 401
    session.post.return_value.text = 'sensitive-provider-body'
    with pytest.raises(ProviderError) as error:
        post_json(session, 'https://example.test', data={'client_secret': 'test-secret'})
    assert str(error.value) == 'Provider request failed with HTTP 401; body suppressed'
    session.post.return_value.json.assert_not_called()
    session.post.side_effect = requests.ConnectionError('sensitive-request-details')
    with pytest.raises(ProviderError, match='Provider connection failed') as error:
        post_json(session, 'https://example.test')
    assert 'sensitive' not in str(error.value)


def test_metadata_pagination_is_bounded_and_never_follows_provider_urls():
    session = Mock()
    responses = [Mock(status_code=200), Mock(status_code=200)]
    responses[0].json.return_value = {'features': [], 'context': {'next': 100}}
    responses[1].json.return_value = {'features': [], 'context': {}}
    session.post.side_effect = responses
    items, pages = search_catalog(session, 'isolated-test-token', {}, 'isolated-test-interval')
    assert items == [] and pages == 2
    calls = session.post.call_args_list
    assert calls[0].args == calls[1].args
    assert calls[1].kwargs['allow_redirects'] is False
    assert calls[1].kwargs['json']['next'] == 100
    session.post.side_effect = None
    session.post.return_value = responses[0]
    with pytest.raises(ProviderError, match='repeated'):
        search_catalog(session, 'isolated-test-token', {}, 'isolated-test-interval')
