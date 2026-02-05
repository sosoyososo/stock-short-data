"""
Network utilities with proxy bypass support and robust retry mechanism.
"""
import logging
import os
import sys
from typing import Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Add project root to path for imports when running as module
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

logger = logging.getLogger(__name__)


class RetryableRequestException(RuntimeError):
    """Exception that can be retried"""
    pass


class NonRetryableRequestException(RuntimeError):
    """Exception that should not be retried"""
    pass


def create_retry_strategy(
    total: int = 5,
    backoff_factor: float = 2.0,
    connect_timeout: int = 10,
    read_timeout: int = 30,
) -> dict:
    """
    Create a comprehensive retry strategy for API requests.

    Args:
        total: Total number of retry attempts
        backoff_factor: Multiplier for backoff between retries
        connect_timeout: Connection timeout in seconds
        read_timeout: Read timeout in seconds

    Returns:
        Dictionary with retry config and timeout settings
    """
    return {
        'total': total,
        'backoff_factor': backoff_factor,
        'status_forcelist': [429, 500, 502, 503, 504],
        'connect_timeout': connect_timeout,
        'read_timeout': read_timeout,
    }


def get_direct_session(
    retry_config: Optional[dict] = None,
    pool_connections: int = 10,
    pool_maxsize: int = 10,
    proxy: Optional[str] = None,
) -> requests.Session:
    """
    Create a requests session with retry strategy and proxy bypass.

    Args:
        retry_config: Optional retry configuration dict. If None, uses default.
        pool_connections: Number of connection pools to cache
        pool_maxsize: Maximum connections to keep in each pool
        proxy: Optional proxy URL (e.g., 'http://127.0.0.1:1082')

    Returns:
        A configured requests Session with proxy bypass and retry strategy.
    """
    session = requests.Session()

    if retry_config is None:
        retry_config = create_retry_strategy()

    # If proxy is provided, use it for all requests
    if proxy:
        session.proxies = {
            'http': proxy,
            'https': proxy,
        }
        logger.info(f"[INFO] Using proxy: {proxy}")
    else:
        # Define domains that should bypass proxy
        no_proxy_domains = [
            'eastmoney.com',
            '*.eastmoney.com',
            'sina.com.cn',
            '*.sina.com.cn',
            '163.com',
            '*.163.com',
            'qq.com',
            '*.qq.com',
            'ifeng.com',
            '*.ifeng.com',
        ]

        # Get current no_proxy from environment
        current_no_proxy = os.environ.get('no_proxy', os.environ.get('NO_PROXY', ''))

        # Add our domains
        if current_no_proxy:
            no_proxy_str = current_no_proxy + ',' + ','.join(no_proxy_domains)
        else:
            no_proxy_str = ','.join(no_proxy_domains)

        session.trust_env = False  # Ignore environment proxy settings

    # Configure retry strategy with urllib3 Retry
    retry_strategy = Retry(
        total=retry_config['total'],
        backoff_factor=retry_config['backoff_factor'],
        status_forcelist=retry_config['status_forcelist'],
        raise_on_status=True,
    )

    # Create adapter with retry strategy and connection pooling
    adapter = HTTPAdapter(
        max_retries=retry_strategy,
        pool_connections=pool_connections,
        pool_maxsize=pool_maxsize,
    )
    session.mount("http://", adapter)
    session.mount("https://", adapter)

    # Store timeout config for later use
    session.timeout = (retry_config['connect_timeout'], retry_config['read_timeout'])

    return session


def retry_request(
    url: str,
    session: requests.Session,
    method: str = "GET",
    params: dict = None,
    headers: dict = None,
    json_data: dict = None,
    max_retries: int = 5,
    initial_delay: float = 1.0,
    max_delay: float = 60.0,
    retry_on_connection_errors: bool = True,
) -> requests.Response:
    """
    Make an HTTP request with automatic retry on transient failures.

    This function handles:
    - Connection errors (ProtocolError, ConnectionError, etc.)
    - HTTP 429 rate limiting with proper backoff
    - HTTP 5xx server errors
    - Read timeouts

    Args:
        url: Request URL
        session: requests Session to use
        method: HTTP method (GET, POST, etc.)
        params: Query parameters
        headers: HTTP headers
        json_data: JSON body data
        max_retries: Maximum number of retry attempts
        initial_delay: Initial delay between retries (seconds)
        max_delay: Maximum delay between retries (seconds)
        retry_on_connection_errors: Whether to retry on connection errors

    Returns:
        requests.Response object

    Raises:
        RetryableRequestException: If all retries are exhausted
        NonRetryableRequestException: On non-retryable errors
    """
    import time

    default_headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': '*/*',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    }

    if headers:
        default_headers.update(headers)

    last_exception = None
    attempt = 0

    while attempt < max_retries:
        attempt += 1
        delay = min(initial_delay * (2 ** (attempt - 1)), max_delay)

        try:
            # Make the request
            response = session.request(
                method=method,
                url=url,
                params=params,
                headers=default_headers,
                json=json_data,
                timeout=session.timeout,
            )

            # Check if we should retry based on status code
            if response.status_code == 429:
                # Rate limited - wait longer
                wait_time = int(response.headers.get('Retry-After', delay))
                wait_time = min(wait_time, max_delay)
                logger.warning(f"[{url}] Rate limited (429), waiting {wait_time}s before retry ({attempt}/{max_retries})")
                time.sleep(wait_time)
                continue

            if 500 <= response.status_code < 600:
                # Server error - retry
                logger.warning(f"[{url}] Server error {response.status_code}, retrying ({attempt}/{max_retries})")
                time.sleep(delay)
                continue

            # Success or client error (4xx except 429)
            if response.status_code < 400:
                return response
            else:
                # Client error - don't retry
                raise NonRetryableRequestException(
                    f"Client error {response.status_code}: {response.text[:200]}"
                )

        except requests.exceptions.ConnectionError as e:
            last_exception = e
            if retry_on_connection_errors:
                logger.warning(f"[{url}] Connection error, retrying ({attempt}/{max_retries}): {e}")
                time.sleep(delay)
                continue
            else:
                raise RetryableRequestException(
                    f"Connection error for URL [{url}]: {e}"
                )

        except requests.exceptions.Timeout as e:
            last_exception = e
            logger.warning(f"[{url}] Timeout ({session.timeout[1]}s), retrying ({attempt}/{max_retries}): {e}")
            time.sleep(delay)
            continue

        except requests.exceptions.RequestException as e:
            # Other request errors - include URL in error
            raise NonRetryableRequestException(
                f"Request failed for URL [{url}]: {e}"
            )

    # All retries exhausted
    if last_exception:
        raise RetryableRequestException(
            f"Failed after {max_retries} attempts for URL [{url}]: {last_exception}"
        )
    raise RetryableRequestException(f"Failed after {max_retries} attempts for URL [{url}]")


def get_eastmoney_data(url: str, params: dict = None, headers: dict = None) -> dict:
    """
    Fetch data from eastmoney.com bypassing system proxy with retry support.

    Args:
        url: API endpoint URL
        params: Query parameters
        headers: HTTP headers

    Returns:
        JSON response data

    Raises:
        RetryableRequestException: If all retries are exhausted
    """
    session = get_direct_session()

    try:
        response = retry_request(url, session, params=params, headers=headers)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        raise RetryableRequestException(f"Failed to fetch data from eastmoney: {e}")


def get_sina_data(url: str, params: dict = None) -> dict:
    """
    Fetch data from sina.com.cn bypassing system proxy.
    """
    session = get_direct_session()

    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    }

    try:
        response = session.get(url, params=params, headers=headers, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Failed to fetch data from sina: {e}")
