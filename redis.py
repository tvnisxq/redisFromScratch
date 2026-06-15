# ============================================================================
# SIMPLE REDIS SERVER IMPLEMENTATION IN PYTHON
# ============================================================================
# This is a simplified Redis-like server that demonstrates:
# 1. Socket programming with gevent (lightweight async library)
# 2. RESP (Redis Serialization Protocol) for client-server communication
# 3. In-memory key-value data store
# 4. Handling multiple concurrent client connections
# ============================================================================

from gevent import socket
from gevent.pool import Pool
from gevent.server import StreamServer

from collections import namedtuple
from io import BytesIO
from socket import error as socket_error


# ============================================================================
# EXCEPTION CLASSES - Used to control the request-response loop
# ============================================================================

class CommandError(Exception):
    """Raised when client sends an invalid command or syntax error"""
    pass


class Disconnect(Exception):
    """Raised when client disconnects or sends empty data"""
    pass


# Named tuple to represent error responses sent to clients
# Example: Error(message='Unknown command "BADCMD"')
Error = namedtuple('Error', ('message',))


# ============================================================================
# PROTOCOL HANDLER CLASS
# ============================================================================
# This class handles encoding/decoding of the RESP (Redis Serialization Protocol)
# The protocol uses specific prefix characters to indicate data types:
#   + = Simple String
#   - = Error
#   : = Integer
#   $ = Binary String/Bulk String
#   * = Array
#   % = Dictionary
# ============================================================================

class ProtocolHandler(object):
    def __init__(self):
        """Initialize the protocol handler with a mapping of prefix bytes to handler methods"""
        # Maps the first byte of a request to the appropriate handler function
        # This makes it easy to dispatch different data types
        self.handlers = {
            b'+': self.handle_simple_string,  # Simple strings (rarely used in requests)
            b'-': self.handle_error,           # Error responses
            b':': self.handle_integer,         # Integers
            b'$': self.handle_string,          # Binary/bulk strings (main data type)
            b'*': self.handle_array,           # Arrays of mixed data types
            b'%': self.handle_dict}            # Dictionaries/hash maps

    def handle_request(self, socket_file):
        """
        Parse an incoming client request from the socket.
        Reads the first byte to determine the data type, then delegates to the
        appropriate handler method.
        """
        # Read the first byte which tells us what data type follows
        first_byte = socket_file.read(1)
        
        # If no data was read, client has disconnected
        if not first_byte:
            raise Disconnect()
        
        try:
            # Call the appropriate handler based on the prefix byte
            # For example: if first_byte is '$', call handle_string()
            return self.handlers[first_byte](socket_file)
        except KeyError:
            # If the prefix byte is not recognized, it's a bad request
            raise CommandError('bad request')

    def handle_simple_string(self, socket_file):
        """
        Handle simple strings (prefix: +)
        Format: +{string}\r\n
        Example: +OK\r\n
        """
        # Read until \r\n and strip those characters
        return socket_file.readline().rstrip(b'\r\n')

    def handle_error(self, socket_file):
        """
        Handle error messages (prefix: -)
        Format: -{error message}\r\n
        Example: -ERR unknown command "BADCMD"\r\n
        Returns an Error namedtuple
        """
        # Read the error message and wrap it in an Error object
        return Error(socket_file.readline().rstrip(b'\r\n'))

    def handle_integer(self, socket_file):
        """
        Handle integers (prefix: :)
        Format: :{number}\r\n
        Example: :42\r\n
        Returns the integer value
        """
        # Read the integer value directly, no length prefix needed
        return int(socket_file.readline().rstrip(b'\r\n'))

    def handle_string(self, socket_file):
        """
        Handle binary/bulk strings (prefix: $)
        This is the most common data type for storing actual data.
        Format: ${length}\r\n{data}\r\n
        Example: $6\r\nfoobar\r\n
        """
        # First, read the length of the string
        length = int(socket_file.readline().rstrip(b'\r\n'))
        
        # Special case: -1 means NULL value
        if length == -1:
            return None
        
        # Add 2 to length to account for the trailing \r\n
        length += 2
        
        # Read the specified number of bytes and strip the trailing \r\n
        return socket_file.read(length)[:-2]

    def handle_array(self, socket_file):
        """
        Handle arrays (prefix: *)
        Arrays contain multiple elements of potentially different types.
        Format: *{number of elements}\r\n{element1}\r\n{element2}...\r\n
        Example: *2\r\n$3\r\nGET\r\n$5\r\nmykey\r\n
        """
        # Read how many elements are in the array
        num_elements = int(socket_file.readline().rstrip(b'\r\n'))
        
        # Recursively call handle_request for each element
        # This allows arrays to contain mixed types (strings, ints, other arrays, etc.)
        return [self.handle_request(socket_file) for _ in range(num_elements)]

    def handle_dict(self, socket_file):
        """
        Handle dictionaries/hashmaps (prefix: %)
        Dictionaries are stored as alternating key-value pairs.
        Format: %{number of key-value pairs}\r\n{key1}\r\n{value1}\r\n{key2}\r\n{value2}...\r\n
        """
        # Read how many key-value pairs are in the dict
        num_items = int(socket_file.readline().rstrip(b'\r\n'))
        
        # Read 2*num_items elements (each pair has a key and value)
        elements = [self.handle_request(socket_file) for _ in range(num_items * 2)]
        
        # Zip them into key-value pairs and convert to dict
        # elements[::2] gets all even indices (keys), elements[1::2] gets odd indices (values)
        return dict(zip(elements[::2], elements[1::2]))

    def write_response(self, socket_file, data):
        """
        Serialize a Python object into RESP format and send it to the client.
        This is the reverse operation of handle_request.
        """
        # Create a BytesIO buffer to build the response
        buf = BytesIO()
        
        # Recursively serialize the data
        self._write(buf, data)
        
        # Seek to start of buffer and write everything to socket
        buf.seek(0)
        socket_file.write(buf.getvalue())
        socket_file.flush()  # Make sure data is sent immediately

    def _write(self, buf, data):
        """
        Recursively serialize Python objects to RESP format.
        Handles: bytes, str, int, Error, list, tuple, dict, and None.
        """
        # Convert strings to bytes for consistent handling
        if isinstance(data, str):
            data = data.encode('utf-8')

        # Handle bytes (bulk strings) - most common response type
        if isinstance(data, bytes):
            # Format: ${length}\r\n{data}\r\n
            buf.write(b'$%d\r\n%s\r\n' % (len(data), data))
        
        # Handle integers - used for counts and status codes
        elif isinstance(data, int):
            # Format: :{integer}\r\n
            buf.write(b':%d\r\n' % data)
        
        # Handle Error objects - send error responses
        elif isinstance(data, Error):
            # Format: -{error message}\r\n
            buf.write(b'-%s\r\n' % data.message)
        
        # Handle lists and tuples - send as arrays
        elif isinstance(data, (list, tuple)):
            # Format: *{count}\r\n{element1}\r\n{element2}...\r\n
            buf.write(b'*%d\r\n' % len(data))
            # Recursively serialize each element
            for item in data:
                self._write(buf, item)
        
        # Handle dictionaries - send as hashmaps
        elif isinstance(data, dict):
            # Format: %{count}\r\n{key1}\r\n{value1}...\r\n
            buf.write(b'%%%d\r\n' % len(data))
            # For each key-value pair, serialize both key and value
            for key in data:
                self._write(buf, key)
                self._write(buf, data[key])
        
        # Handle None - special case for NULL
        elif data is None:
            # Format: $-1\r\n (bulk string with length -1)
            buf.write(b'$-1\r\n')
        
        # If we got something unexpected, that's an error
        else:
            raise CommandError('unrecognized type: %s' % type(data))


# ============================================================================
# SERVER CLASS
# ============================================================================
# Manages the TCP server, client connections, and command execution
# ============================================================================

class Server(object):
    def __init__(self, host='127.0.0.1', port=31337, max_clients=64):
        """
        Initialize the Redis server.
        
        Args:
            host: IP address to bind to (default: localhost)
            port: Port to listen on (default: 31337)
            max_clients: Maximum concurrent client connections
        """
        # Create a connection pool for gevent to manage concurrent clients
        # Each client runs in its own greenlet (lightweight "thread")
        self._pool = Pool(max_clients)
        
        # Create the TCP server that listens for incoming connections
        # When a client connects, connection_handler() is called
        self._server = StreamServer(
            (host, port),
            self.connection_handler,
            spawn=self._pool)

        # Initialize the protocol handler for encoding/decoding RESP
        self._protocol = ProtocolHandler()
        
        # The actual in-memory key-value store
        # All data is stored here; it's lost when the server stops
        self._kv = {}
        
        # Create a command dispatch table: command name -> method
        self._commands = self.get_commands()

    def get_commands(self):
        """
        Return a dictionary mapping command names to their handler methods.
        This makes it easy to add new commands.
        """
        return {
            'GET': self.get,       # Retrieve value by key
            'SET': self.set,       # Store key-value pair
            'DELETE': self.delete, # Remove a key
            'FLUSH': self.flush,   # Clear entire database
            'MGET': self.mget,     # Get multiple values
            'MSET': self.mset}     # Set multiple key-value pairs

    def connection_handler(self, conn, address):
        """
        Handle a single client connection.
        This runs in its own greenlet and processes all requests from that client.
        
        Args:
            conn: The socket object for this client
            address: The client's IP address and port
        """
        # Convert the raw socket into a file-like object for easier reading/writing
        socket_file = conn.makefile('rwb')

        # Process requests in a loop until the client disconnects
        while True:
            try:
                # Parse the incoming request from the client
                data = self._protocol.handle_request(socket_file)
            except Disconnect:
                # Client disconnected or sent empty data; exit the loop
                break

            try:
                # Execute the command and get the response
                resp = self.get_response(data)
            except CommandError as exc:
                # If there was an error executing the command, send error response
                resp = Error(exc.args[0])

            # Send the response back to the client
            self._protocol.write_response(socket_file, resp)

    def get_response(self, data):
        """
        Parse client request and execute the appropriate command.
        
        Args:
            data: Parsed request data (usually a list/array)
        
        Returns:
            The result of the command execution
        """
        # Commands come in as arrays/lists of strings
        # If it's not a list, try to split it as a simple string (rarely happens)
        if not isinstance(data, list):
            try:
                data = data.split()
            except:
                raise CommandError('Request must be list or simple string.')

        # Request must have at least a command name
        if not data:
            raise CommandError('Missing command')

        # Extract the command name (first element) and convert to uppercase
        # The protocol returns bytes, so we need to decode it to string
        command = data[0]
        if isinstance(command, bytes):
            command = command.decode('utf-8')
        command = command.upper()
        
        # Check if the command is recognized
        if command not in self._commands:
            raise CommandError('Unrecognized command: %s' % command)

        # Call the command handler with any remaining arguments
        # data[1:] are the arguments to the command
        return self._commands[command](*data[1:])

    # ========================================================================
    # COMMAND IMPLEMENTATIONS
    # ========================================================================
    # These methods implement the actual Redis commands

    def get(self, key):
        """GET <key> - Retrieve the value associated with a key"""
        # Return the value from the dict, or None if key doesn't exist
        return self._kv.get(key)

    def set(self, key, value):
        """SET <key> <value> - Store a value under a key"""
        # Store the key-value pair
        self._kv[key] = value
        # Return 1 to indicate success
        return 1

    def delete(self, key):
        """DELETE <key> - Remove a key from the database"""
        # Check if key exists
        if key in self._kv:
            # If yes, delete it
            del self._kv[key]
            # Return 1 to indicate successful deletion
            return 1
        # Return 0 if key didn't exist
        return 0

    def flush(self):
        """FLUSH - Clear the entire database"""
        # Get the number of items before clearing (for the response)
        kvlen = len(self._kv)
        # Clear all data
        self._kv.clear()
        # Return count of items that were deleted
        return kvlen

    def mget(self, *keys):
        """MGET <key1> <key2> ... - Get values for multiple keys at once"""
        # Fetch the value for each key (None if key doesn't exist)
        return [self._kv.get(key) for key in keys]

    def mset(self, *items):
        """MSET <key1> <value1> <key2> <value2> ... - Set multiple key-value pairs"""
        # items is a flat list of alternating keys and values
        # items[::2] gets keys, items[1::2] gets values
        data = list(zip(items[::2], items[1::2]))
        # Store each key-value pair
        for key, value in data:
            self._kv[key] = value
        # Return the number of key-value pairs that were set
        return len(data)

    def run(self):
        """Start the server and listen for incoming client connections"""
        print('Starting Redis server on 127.0.0.1:31337...')
        self._server.serve_forever()


# ============================================================================
# CLIENT CLASS
# ============================================================================
# A client library for communicating with the Redis server
# ============================================================================

class Client(object):
    def __init__(self, host='127.0.0.1', port=31337):
        """
        Initialize a client connection to the Redis server.
        
        Args:
            host: Server IP address
            port: Server port
        """
        # Use the same protocol handler to send/receive data
        self._protocol = ProtocolHandler()
        
        # Create a TCP socket and connect to server
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.connect((host, port))
        
        # Create a file-like wrapper for easier reading/writing
        self._fh = self._socket.makefile('rwb')

    def execute(self, *args):
        """
        Send a command to the server and get the response.
        
        Args:
            *args: Command and arguments (e.g., 'GET', 'mykey')
        
        Returns:
            The server's response (deserialized from RESP format)
        """
        # Send the command as an array to the server
        self._protocol.write_response(self._fh, args)
        
        # Read and parse the server's response
        resp = self._protocol.handle_request(self._fh)
        
        # If the response is an error, raise it as an exception
        if isinstance(resp, Error):
            raise CommandError(resp.message)
        
        # Return the successful response
        return resp

    # Convenience methods for each command (optional, but makes the API nicer)
    
    def get(self, key):
        """Get the value for a key"""
        return self.execute('GET', key)

    def set(self, key, value):
        """Set a key-value pair"""
        return self.execute('SET', key, value)

    def delete(self, key):
        """Delete a key"""
        return self.execute('DELETE', key)

    def flush(self):
        """Clear the entire database"""
        return self.execute('FLUSH')

    def mget(self, *keys):
        """Get values for multiple keys"""
        return self.execute('MGET', *keys)

    def mset(self, *items):
        """Set multiple key-value pairs"""
        return self.execute('MSET', *items)


# ============================================================================
# MAIN EXECUTION
# ============================================================================
# Run this script directly to start the server
# Then connect from another terminal using the Client class

if __name__ == '__main__':
    # Monkey patch: Makes gevent work seamlessly with standard library
    # This allows gevent greenlets to use regular socket calls
    from gevent import monkey
    monkey.patch_all()
    
    # Create and start the server
    Server().run()