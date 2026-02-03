from voice_agent import DEFAULT_CONFIG, VoiceAgent


def main():
    agent = VoiceAgent(DEFAULT_CONFIG)
    agent.start()


if __name__ == "__main__":
    main()
