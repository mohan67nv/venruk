import xml.etree.ElementTree as ET


def parse_xml(xml_data: str) -> None:
    ET.fromstring(xml_data)
