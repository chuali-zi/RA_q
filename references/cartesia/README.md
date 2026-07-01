# Cartesia References

Cartesia provider support uses Sonic 3.5 via the TTS bytes API.

- Voice selection lives in `config/providers/cartesia/voices.yaml`
- API key and output settings live in `.env`
- Dialogue transcripts stay pure: reference text is not inserted into the spoken transcript
- Existing Volcengine script/character refs are recorded in Cartesia manifests for audit
- Sonic API controls currently map supported delivery cues into `generation_config`
