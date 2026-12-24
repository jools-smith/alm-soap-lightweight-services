import textwrap
from dataclasses import dataclass
from string import Template
from xml.etree import ElementTree as ET

from requests import Response

from SoapRequest import SoapRequest


@dataclass()
class GetEntitlementCount:
    producer: str
    token: str

    request_body = ""


    body = Template(textwrap.dedent("""
        <urn:queryParams>
        <urn:entitlementId>
        <urn:value>$entitlement_id</urn:value>
        <urn:searchType>$search_type</urn:searchType>
        </urn:entitlementId>
        </urn:queryParams>
        """).strip())

    def get_request(self) -> SoapRequest:
        return SoapRequest(
            producer=self.producer,
            service='v10/EntitlementOrderService',
            endpoint='getEntitlementCountRequest',
            token=self.token,
            urn='urn:v10.webservices.operations.flexnet.com'
        )

    def execute(self, entitlement_id: str, search_type: str) -> tuple[SoapRequest, Response | None]:
        request_body = self.body.substitute(
            entitlement_id=entitlement_id,
            search_type=search_type
        )

        request = self.get_request()
        return request, request.post(request_body)
