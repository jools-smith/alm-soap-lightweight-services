import xml.etree.ElementTree as ET
from dataclasses import dataclass
from string import Template

from requests import Response

from SoapRequest import SoapRequest


@dataclass()
class CreateSuite:
    producer:str
    token:str

    request_body = ""

    product_body = Template(
        "<urn:product>"
        "<urn:productIdentifier>"
        "<urn:primaryKeys>"
        "<urn:name>$name</urn:name>"
        "<urn:version>$version</urn:version>"
        "</urn:primaryKeys>"
        "</urn:productIdentifier>"
        "<urn:count>$count</urn:count>"
        "</urn:product>"
    )

    body = Template(
        "<urn:uniformSuite>"
        "<urn:suiteName><![CDATA[$name]]></urn:suiteName>"
        "<urn:version>$version</urn:version>"
        "<urn:description><![CDATA[$description]]></urn:description>"
        "<urn:licenseTechnology>"
        "<urn:primaryKeys>"
        "<urn:name>$license_technology</urn:name>"
        "</urn:primaryKeys>"
        "</urn:licenseTechnology>"
        "<urn:licenseGenerator>"
        "<urn:primaryKeys>"
        "<urn:name>$license_generator</urn:name>"
        "</urn:primaryKeys>"
        "</urn:licenseGenerator>"
        "<urn:products>$products</urn:products>"
        "<urn:licenseModels>"
        "<urn:licenseModel>"
        "<urn:primaryKeys>"
        "<urn:name>$license_models</urn:name>"
        "</urn:primaryKeys>"
        "</urn:licenseModel>"
        "</urn:licenseModels>"
        "<urn:usedOnDevice>true</urn:usedOnDevice>"
        
        "<urn:productAttributes>$attributes</urn:productAttributes>"
        
        "</urn:uniformSuite>"
    )

    string_attribute_body = Template(
        "<urn:attribute>"
        "<urn:attributeName>$name</urn:attributeName>"
        "<urn:stringValue>$value</urn:stringValue>"
        "</urn:attribute>"
    )

    boolean_attribute_body = Template(
        "<urn:attribute>"
        "<urn:attributeName>$name</urn:attributeName>"
        "<urn:booleanValue>$value</urn:booleanValue>"
        "</urn:attribute>"
    )

    def make_string_attribute(self, name: str, value: str) -> str:
        return self.string_attribute_body.substitute(
            name=name,
            value=value
        )

    def make_boolean_attribute(self, name: str, value: str) -> str:
        return self.boolean_attribute_body.substitute(
            name=name,
            value=value
        )

    def get_request(self) -> SoapRequest:
        return SoapRequest(
            producer=self.producer,
            service='v3/ProductPackagingService',
            version='v3',
            endpoint='setUniformSuiteStateRequest',
            token=self.token
        )

    def make_product(self, name:str, version:str, count:str) -> str:
        return self.product_body.substitute(
            name=name,
            version=version,
            count=count
        )

    def execute(self,
        name:str,
        version:str,
        description:str, technology:str, generator:str, models:str, products:list[str], attributes:list[str]) -> Response:

        self.request_body = self.body.substitute(
            name=name,
            version=version,
            description=description,
            license_technology=technology,
            license_generator=generator,
            license_models=models,
            products="".join(products),
            attributes="".join(attributes)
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


