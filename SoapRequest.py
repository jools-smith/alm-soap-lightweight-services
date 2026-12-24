import textwrap
from dataclasses import dataclass
from string import Template

import requests
from requests import Response
import xml.etree.ElementTree as ET

@dataclass
class SoapRequest:
    producer: str
    service: str
    # _version: str
    endpoint: str
    token: str
    urn: str
    body: Template
    response: Response | None = None
    soap_request_payload: str | None = None

    body = Template(textwrap.dedent("""
    <soapenv:Envelope
        xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
        xmlns:urn="$urn">
        <soapenv:Header/>
        <soapenv:Body>
            <urn:$endpoint>
                $payload
            </urn:$endpoint>
        </soapenv:Body>
    </soapenv:Envelope>
    """).strip())

    def get_soap_payload(self, content:str) -> str:
       return self.body.substitute(
            urn=self.urn,
            endpoint=self.endpoint,
            payload=content
       )


    def post(self, body:str) -> Response | None:

        self.soap_request_payload = self.get_soap_payload(body)

        self.response = requests.post(
            f'https://{self.producer}/flexnet/services/{self.service}',
            data=self.soap_request_payload,
            headers={
                "Content-Type": "text/xml; charset=utf-8",
                "SOAPAction": ''"#POST"'',
                "Authorization": f"Bearer {self.token}"
            },
            timeout=60
        )

        return self.response

    def get_tag(self, tag_name:str) -> str:

        if not self.response.content:
            return "NO CONTENT"

        root = ET.fromstring(self.response.content)

        ns = {
            "fn": f"{self.urn}"
        }

        tags = root.findall(f".//fn:{tag_name}", ns)
        # Get common response status
        # tag = root.findtext(f".//fn:statusInfo/fn:{tag_name}", namespaces=ns)

        # No errors if successful
        if tags:
            return tags[0].text.strip()
        else:
            return ""


    def get_failed_reasons(self) -> list[str]:

        if not self.response.content:
            return ["No response content"]

        root = ET.fromstring(self.response.content)

        ns = {
            "fn": f"{self.urn}"
        }

        # # Get common response status
        # status = root.findtext(".//fn:statusInfo/fn:status", namespaces=ns)
        #
        # # No errors if successful
        # if status and status.strip().upper() == "SUCCESS":
        #     return []

        # Otherwise collect all reason tags
        reasons = root.findall(".//fn:reason", ns)

        return [
            reason.text.strip()
            for reason in reasons
            if reason.text and reason.text.strip()
        ]