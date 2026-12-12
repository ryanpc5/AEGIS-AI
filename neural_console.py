import json

from core.neural_training import NeuralTrainer


def display(data):

    print(json.dumps(data, indent=4))


def main():

    trainer = NeuralTrainer()

    while True:

        print("\n" + "=" * 50)
        print("AEGIS NEURAL INTELLIGENCE")
        print("=" * 50)

        print("1. Neural network status")
        print("2. Train for 1000 epochs")
        print("3. Train for 3000 epochs")
        print("4. View neural predictions")
        print("5. View training history")
        print("6. Test custom inputs")
        print("7. Exit")

        choice = input("\nSelect option: ").strip()

        if choice == "1":

            status = trainer.status()
            status.pop("history", None)

            display(status)

        elif choice in ("2", "3"):

            epochs = 1000 if choice == "2" else 3000

            confirm = input(
                "Authorize neural training? (yes/no): "
            )

            if confirm.lower().strip() == "yes":

                display(
                    trainer.train(
                        epochs=epochs,
                        operator_enabled=True
                    )
                )

        elif choice == "4":

            display(trainer.predictions())

        elif choice == "5":

            display(trainer.history()[-20:])

        elif choice == "6":

            if trainer.ethics.is_shutdown():

                print("AEGIS shutdown is active.")
                continue

            try:

                a = float(input("Input A (0 or 1): "))
                b = float(input("Input B (0 or 1): "))

                if a not in (0, 1) or b not in (0, 1):
                    raise ValueError("Use zero or one")

                inputs = [a, b, 0, 0, 0, 0, 0, 0]

                prediction = trainer.network.predict(inputs)

                display({
                    "inputs": [a, b],
                    "prediction": prediction,
                    "classification": int(
                        prediction >= 0.5
                    )
                })

            except ValueError as error:

                print(str(error))

        elif choice == "7":

            print("Neural intelligence console closed.")
            break

        else:

            print("Invalid selection")


if __name__ == "__main__":
    main()
