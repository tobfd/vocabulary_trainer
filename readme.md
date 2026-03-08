# Vocabulary Trainer
Simple, minimalistic, and practical vocabulary trainer.

![Start Screen](.github/start_screen.png)

## Installation

### Portable (Recommended)
1. Download the latest [Vocabulary-Trainer.zip](https://github.com/tobfd/vocabulary_trainer/releases/latest/download/Vocabulary-Trainer.zip)
2. Extract the ``.zip`` file
3. Run ``Vocabulary-Trainer.exe``

### Installer
1. Download the latest [setup.exe](https://github.com/tobfd/vocabulary_trainer/releases/latest/download/setup.exe)
2. Run the ``setup.exe``
3. Follow the installation instructions

## Run from Source (Python)
If you have Python installed, you can run the application directly without installing it:

1. Clone the repository
   ```bash
   git clone https://github.com/tobfd/vocabulary_trainer.git
   cd vocabulary_trainer
   ```
2. Install the dependencies
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application
   ```bash
   python main.py
   ```

## Usage

### Vocabularies

![Vocabularies](.github/vocabularies.png)

#### Manually add a vocabulary
1. Click the ``Vocabularies`` button
2. Write the vocabulary in the following format

English:
You can add multiple translations by separating them with a comma (,). Spaces are optional but accepted
```text
false, wrong
```
German:
```text
falsch
```
3. Click the ``Add`` button or press ``ENTER``
#### Import many vocabularies
1. Click the ``Import`` button in the ``Vocabularies`` window
2. Select a .txt file with the following format:
```text
false,wrong:Falsch
door:Tür
hello:Hallo
exam,test:Test
window:Fenster
```
The vocabulary is added
### Save
1. Click the ``Save`` button in the ``Vocabularies`` window
2. Choose a directory where you want to save the .txt file

### Remove a vocabulary
1. Click the ``Vocabularies`` button
2. Click on the vocabulary you want to remove
3. Click the ``Remove`` button or press ``DEL``
4. The vocabulary will be removed

### Learn

![Learning](.github/learning.png)

#### Learn random vocabularies
1. Click the ``Learn`` button
2. Type your answer in the input field
3. Submit your answer by pressing ``ENTER`` or clicking the ``Submit`` button
#### Learn all the wrong words
1. Click on the ``Learn wrong vocabularies`` button
2. Enter the correct answers for the words you got wrong

### Stats

![Stats](.github/stats.png)

### Settings
1. press ``WIN + R``
2. Type ```%localappdata%\tobfd``` and press ``OK`` or ``ENTER``
4. open the ``config.yaml``
5. Modify the settings as needed. Refer to the setting descriptions available in the ``config.yaml`` file on GitHub
