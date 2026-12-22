
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin


def audit_website(website_url):

    # STEP 1: Validate URL

    website_url = website_url.strip()

    if not website_url:
        return {"error": "Please enter a website URL."}

    if not website_url.startswith(("http://", "https://")):
        website_url = "https://" + website_url

    parsed_url = urlparse(website_url)

    if not parsed_url.hostname:
        return {"error": "Invalid website URL."}

    if parsed_url.scheme not in ("http", "https"):
        return {"error": "Only HTTP and HTTPS websites are supported."}

    # STEP 2: Fetch website

    headers = {
        "User-Agent": (
            "TUSDIOWebsiteAudit/0.1 "
            "(public website technical analysis)"
        )
    }

    try:
        response = requests.get(
            website_url,
            headers=headers,
            timeout=15,
            allow_redirects=True
        )

        response.raise_for_status()

    except requests.exceptions.Timeout:
        return {"error": "Website request timed out."}

    except requests.exceptions.SSLError:
        return {"error": "SSL certificate verification failed."}

    except requests.exceptions.RequestException as error:
        return {"error": f"Website request failed: {error}"}

    # STEP 3: Parse HTML

    soup = BeautifulSoup(response.text, "html.parser")

    final_url = response.url
    final_domain = urlparse(final_url).hostname

    title = soup.title.get_text(strip=True) if soup.title else ""

    meta_description = soup.find(
        "meta",
        attrs={"name": "description"}
    )

    description = (
        meta_description.get("content", "").strip()
        if meta_description else ""
    )

    # STEP 4: Extract headings

    h1_headings = [
        heading.get_text(" ", strip=True)
        for heading in soup.find_all("h1")
    ]

    h2_headings = [
        heading.get_text(" ", strip=True)
        for heading in soup.find_all("h2")
    ]

    # STEP 5: Check mobile viewport

    viewport = soup.find(
        "meta",
        attrs={"name": "viewport"}
    )

    mobile_viewport = bool(viewport)

    # STEP 6: Analyze links

    internal_links = 0
    external_links = 0

    for link in soup.find_all("a", href=True):

        href = link["href"].strip()

        if not href or href.startswith(
            ("#", "mailto:", "tel:", "javascript:")
        ):
            continue

        absolute_url = urljoin(final_url, href)
        link_domain = urlparse(absolute_url).hostname

        if link_domain == final_domain:
            internal_links += 1

        elif link_domain:
            external_links += 1

    # STEP 7: Analyze images

    images = soup.find_all("img")

    missing_alt = sum(
        1 for image in images
        if not image.has_attr("alt") or not image["alt"].strip()
    )

    # STEP 8: Identify basic SEO issues

    seo_issues = []

    if not title:
        seo_issues.append("Missing website title.")

    elif len(title) < 15:
        seo_issues.append("Website title may be too short.")

    if not description:
        seo_issues.append("Missing meta description.")

    if not h1_headings:
        seo_issues.append("No H1 heading found.")

    elif len(h1_headings) > 1:
        seo_issues.append("Multiple H1 headings detected.")

    if not mobile_viewport:
        seo_issues.append("Mobile viewport configuration missing.")

    if missing_alt:
        seo_issues.append(
            f"{missing_alt} images are missing ALT text."
        )

    # STEP 9: Generate report

    report = {

        "website": website_url,

        "final_url": final_url,

        "status_code": response.status_code,

        "title": title,

        "title_length": len(title),

        "meta_description": description,

        "description_length": len(description),

        "h1_headings": h1_headings,

        "h2_headings": h2_headings,

        "mobile_viewport": mobile_viewport,

        "internal_links": internal_links,

        "external_links": external_links,

        "total_images": len(images),

        "images_missing_alt": missing_alt,

        "seo_issues": seo_issues,

        "total_seo_issues": len(seo_issues)

    }

    return report
