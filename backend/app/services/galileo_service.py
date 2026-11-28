"""Honest capability reporting; no receiver parser or navigation cryptography is claimed."""
from backend.app.schemas.safehaven import GalileoStatus


def galileo_status():
 return GalileoStatus(supported_positioning_inputs=[],provenance=[
  {'source':'EUSPA Galileo OSNMA reference','url':'https://www.euspa.europa.eu/galileo-osnma'},
  {'source':'EUSPA Galileo EWSS reference','url':'https://www.euspa.europa.eu/galileo-ewss'}],limitations=[
  'No genuine receiver log or supported documented device format has been supplied. Receiver parsing is not implemented.',
  'Position source is unknown; coordinates and browser geolocation do not establish Galileo participation.',
  'OSNMA authenticates navigation message data; receiver reports would not equal independent backend cryptographic verification.',
  'No complete position authentication, jamming immunity or Galileo signal processing is implemented.',
  'Galileo positioning is not road routing. Local warning previews are not satellite reception or transmission.'])
