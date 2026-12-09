BOUNDARY = "----geckoformboundary34a02a8a7b329f30b6a6b74440235503"

CONTENT_TYPE = "multipart/form-data; boundary=" + BOUNDARY


def build(fields):
    parts = []
    for name, value in fields:
        parts.append("--" + BOUNDARY)
        parts.append('Content-Disposition: form-data; name="' + name + '"')
        parts.append("")
        parts.append(str(value))
    parts.append("--" + BOUNDARY + "--")
    parts.append("")
    return "\r\n".join(parts).encode()
