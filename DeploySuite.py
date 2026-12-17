from dataclasses import dataclass
from string import Template
from xml.etree import ElementTree as ET

from requests import Response

from SoapRequest import SoapRequest


@dataclass()
class DeploySuite:
    producer: str
    token: str

    request_body = ""

    suite_body = Template(
        "<urn:suite>"
        "<urn:suiteIdentifier>"
        "<urn:primaryKeys>"
        "<urn:name>$name</urn:name>"
        "<urn:version>$version</urn:version>"
        "</urn:primaryKeys>"
        "</urn:suiteIdentifier>"
        "<urn:stateToSet>$state</urn:stateToSet>"
        "</urn:suite>"
    )

    body = Template(
        "$suites"
    )

    def get_request(self) -> SoapRequest:
        return SoapRequest(
            producer=self.producer,
            service='v4/ProductPackagingService',
            version='v4',
            endpoint='setUniformSuiteStateRequest',
            token=self.token
        )

    def make_suite_body(self, name: str, version: str) -> str:
        return self.suite_body.substitute(
            name=name,
            version=version,
            state="DEPLOYED"
        )


    def execute(self, suites: list[str]) -> Response:
        self.request_body = self.body.substitute(
            suites="".join(suites)
        )

        return self.get_request().post(self.request_body)

    @staticmethod
    def get_failed_reason(xml: str | bytes) -> str | None:
        root = ET.fromstring(xml)

        ns = {
            "fn": "urn:v3.webservices.operations.flexnet.com"
        }

        reason = root.find(
            ".//fn:failedData/fn:failedUniformSuite/fn:reason",
            ns
        )

        return reason.text if reason is not None else None
