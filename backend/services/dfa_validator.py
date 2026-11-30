"""
DFA-based validators for station codes and anomaly codes.

StationCodeDFA validates: ^STA[A-Za-z]{2}[0-9]{3}$
AnomalyCodeDFA validates: ^A[0-9]{2}$
"""


class StationCodeDFA:
    """
    Deterministic Finite Automaton for validating station codes.
    Pattern: ^STA[A-Za-z]{2}[0-9]{3}$
    Example valid input: STAEZ123

    States:
        S0 - Start state
        S1 - After 'S'
        S2 - After 'T'
        S3 - After 'A'
        S4 - After 1st letter (zone char 1)
        S5 - After 2nd letter (zone char 2)
        S6 - After 1st digit
        S7 - After 2nd digit
        S8 - Accept state (after 3rd digit)
        DEAD - Dead/reject state
    """

    def __init__(self):
        self.start_state = 'S0'
        self.accept_states = {'S8'}
        self.current_state = self.start_state

        # Build transition table
        self.transitions = {
            'S0': {},
            'S1': {},
            'S2': {},
            'S3': {},
            'S4': {},
            'S5': {},
            'S6': {},
            'S7': {},
            'S8': {},
            'DEAD': {}
        }

        # S0 -> S1 on 'S'
        self.transitions['S0']['S'] = 'S1'

        # S1 -> S2 on 'T'
        self.transitions['S1']['T'] = 'S2'

        # S2 -> S3 on 'A'
        self.transitions['S2']['A'] = 'S3'

        # S3 -> S4 on any letter [A-Z]
        for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
            self.transitions['S3'][c] = 'S4'

        # S4 -> S5 on any letter [A-Z]
        for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
            self.transitions['S4'][c] = 'S5'

        # S5 -> S6 on any digit [0-9]
        for c in '0123456789':
            self.transitions['S5'][c] = 'S6'

        # S6 -> S7 on any digit [0-9]
        for c in '0123456789':
            self.transitions['S6'][c] = 'S7'

        # S7 -> S8 on any digit [0-9]
        for c in '0123456789':
            self.transitions['S7'][c] = 'S8'

        # All other transitions go to DEAD
        # DEAD is a sink state - all transitions from DEAD go to DEAD

    def _get_next_state(self, current_state, char):
        """Get the next state given current state and input character."""
        if current_state == 'DEAD':
            return 'DEAD'
        return self.transitions.get(current_state, {}).get(char, 'DEAD')

    def validate(self, input_string):
        """
        Validate a station code using the DFA.

        Args:
            input_string: The station code to validate.

        Returns:
            dict with keys: valid (bool), states_visited (list), final_state (str)
        """
        # Normalize to uppercase
        normalized = input_string.upper().strip() if input_string else ''

        self.current_state = self.start_state
        states_visited = [self.current_state]

        for char in normalized:
            self.current_state = self._get_next_state(self.current_state, char)
            states_visited.append(self.current_state)

        is_valid = self.current_state in self.accept_states

        return {
            'valid': is_valid,
            'states_visited': states_visited,
            'final_state': self.current_state,
            'normalized_input': normalized
        }


class AnomalyCodeDFA:
    """
    Deterministic Finite Automaton for validating anomaly codes.
    Pattern: ^A[0-9]{2}$
    Example valid input: A01

    States:
        S0 - Start state
        S1 - After 'A'
        S2 - After 1st digit
        S3 - Accept state (after 2nd digit)
        DEAD - Dead/reject state
    """

    def __init__(self):
        self.start_state = 'S0'
        self.accept_states = {'S3'}
        self.current_state = self.start_state

        # Build transition table
        self.transitions = {
            'S0': {},
            'S1': {},
            'S2': {},
            'S3': {},
            'DEAD': {}
        }

        # S0 -> S1 on 'A'
        self.transitions['S0']['A'] = 'S1'

        # S1 -> S2 on any digit [0-9]
        for c in '0123456789':
            self.transitions['S1'][c] = 'S2'

        # S2 -> S3 on any digit [0-9]
        for c in '0123456789':
            self.transitions['S2'][c] = 'S3'

    def _get_next_state(self, current_state, char):
        """Get the next state given current state and input character."""
        if current_state == 'DEAD':
            return 'DEAD'
        return self.transitions.get(current_state, {}).get(char, 'DEAD')

    def validate(self, input_string):
        """
        Validate an anomaly code using the DFA.

        Args:
            input_string: The anomaly code to validate.

        Returns:
            dict with keys: valid (bool), states_visited (list), final_state (str)
        """
        normalized = input_string.upper().strip() if input_string else ''

        self.current_state = self.start_state
        states_visited = [self.current_state]

        for char in normalized:
            self.current_state = self._get_next_state(self.current_state, char)
            states_visited.append(self.current_state)

        is_valid = self.current_state in self.accept_states

        return {
            'valid': is_valid,
            'states_visited': states_visited,
            'final_state': self.current_state,
            'normalized_input': normalized
        }
