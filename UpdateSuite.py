from dataclasses import dataclass
from string import Template
from xml.etree import ElementTree as ET

from requests import Response

from SoapRequest import SoapRequest


@dataclass()
class UpdateSuite:
    producer: str
    token: str

    request_body = ""


    body = Template(
        "<urn:uniformSuite>"
        "<urn:suiteIdentifier>"
        "<urn:primaryKeys>"
        "<urn:name><![CDATA[$name]]></urn:name>"
        "<urn:version><![CDATA[$version]]></urn:version>"
        "</urn:primaryKeys>"
        "</urn:suiteIdentifier>"
        "<urn:licenseModels>"
        "<urn:licenseModelIdentifiers>"
        "<urn:primaryKeys>"
        "<urn:name><![CDATA[$model_name]]></urn:name>"
        "</urn:primaryKeys>"
        "</urn:licenseModelIdentifiers>"
        "<urn:opType>REPLACE</urn:opType>"
        "</urn:licenseModels>"
        "</urn:uniformSuite>"
    )


    def get_request(self) -> SoapRequest:
        return SoapRequest(
            producer=self.producer,
            service='v3/ProductPackagingService',
            version='v3',
            endpoint='updateUniformSuiteRequest',
            token=self.token
        )


    def execute(self,
        name: str,
        version: str,
        model_name: str
    ) -> Response:
        self.request_body = self.body.substitute(
            name=name,
            version=version,
            model_name=model_name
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
