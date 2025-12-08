# Eren Unal 241ADB152
# python phyton.py -i db.csv

import argparse
import csv
import json
import os
import re
from datetime import datetime
from pathlib import Path


def validate_flight_id(flight_id):
    """Validate flight_id: 2-8 alphanumeric characters"""
    if not flight_id or len(flight_id) < 2 or len(flight_id) > 8:
        return False
    return flight_id.isalnum()


def validate_airport_code(code):
    """Validate airport code: exactly 3 uppercase letters"""
    if not code or len(code) != 3:
        return False
    return code.isupper() and code.isalpha()


def validate_datetime(dt_string):
    """Validate datetime format: YYYY-MM-DD HH:MM"""
    try:
        datetime.strptime(dt_string, "%Y-%m-%d %H:%M")
        return True
    except (ValueError, TypeError):
        return False


def validate_price(price_str):
    """Validate price: must be a positive float"""
    try:
        price = float(price_str)
        return price > 0
    except (ValueError, TypeError):
        return False


def validate_flight_record(record, line_number):
    """
    Validate a single flight record.
    Returns: (is_valid, error_messages, cleaned_record)
    """
    errors = []
    
    # Check if we have all required fields
    required_fields = ['flight_id', 'origin', 'destination', 
                      'departure_datetime', 'arrival_datetime', 'price']
    
    if len(record) != len(required_fields):
        return False, ["missing required fields"], None
    
    # Safely get and strip values, handling None
    flight_id = (record.get('flight_id') or '').strip()
    origin = (record.get('origin') or '').strip()
    destination = (record.get('destination') or '').strip()
    departure = (record.get('departure_datetime') or '').strip()
    arrival = (record.get('arrival_datetime') or '').strip()
    price = (record.get('price') or '').strip()
    
    # Validate flight_id
    if not validate_flight_id(flight_id):
        if len(flight_id) > 8:
            errors.append("flight_id too long (more than 8 characters)")
        else:
            errors.append("invalid flight_id format")
    
    # Validate origin
    if not validate_airport_code(origin):
        errors.append("invalid origin code")
    
    # Validate destination
    if not destination:
        errors.append("missing destination field")
    elif not validate_airport_code(destination):
        errors.append("invalid destination code")
    
    # Validate departure datetime
    if not validate_datetime(departure):
        errors.append("invalid departure datetime")
    
    # Validate arrival datetime
    if not validate_datetime(arrival):
        errors.append("invalid arrival datetime")
    
    # Check if arrival is after departure
    if validate_datetime(departure) and validate_datetime(arrival):
        dep_dt = datetime.strptime(departure, "%Y-%m-%d %H:%M")
        arr_dt = datetime.strptime(arrival, "%Y-%m-%d %H:%M")
        if arr_dt <= dep_dt:
            errors.append("arrival before departure")
    
    # Validate price
    if not validate_price(price):
        try:
            p = float(price)
            if p <= 0:
                errors.append("negative price value")
        except:
            errors.append("invalid price format")
    
    if errors:
        return False, errors, None
    
    # Create cleaned record with proper types
    cleaned_record = {
        'flight_id': flight_id,
        'origin': origin,
        'destination': destination,
        'departure_datetime': departure,
        'arrival_datetime': arrival,
        'price': float(price)
    }
    
    return True, [], cleaned_record


def parse_csv_file(csv_path):
    """
    Parse a single CSV file and return valid flights and errors.
    Returns: (valid_flights, error_lines)
    """
    valid_flights = []
    error_lines = []
    
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            # Read all lines to track line numbers
            lines = f.readlines()
            
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            # Track line number (start at 2 because of header)
            line_num = 2
            
            for row in reader:
                # Get the actual line content for error reporting
                actual_line = lines[line_num - 1].strip() if line_num - 1 < len(lines) else ""
                
                # Skip comment lines and empty lines
                if actual_line.startswith('#') or not actual_line:
                    if actual_line.startswith('#'):
                        error_lines.append(
                            f"Line {line_num}: {actual_line} → comment line, ignored for data parsing"
                        )
                    line_num += 1
                    continue
                
                # Validate the record
                is_valid, errors, cleaned_record = validate_flight_record(row, line_num)
                
                if is_valid:
                    valid_flights.append(cleaned_record)
                else:
                    error_msg = f"Line {line_num}: {actual_line} → {', '.join(errors)}"
                    error_lines.append(error_msg)
                
                line_num += 1
                
    except FileNotFoundError:
        print(f"Error: File '{csv_path}' not found.")
        return [], []
    except Exception as e:
        print(f"Error parsing file '{csv_path}': {e}")
        return [], []
    
    return valid_flights, error_lines


def parse_directory(dir_path):
    """
    Parse all CSV files in a directory and combine results.
    Returns: (valid_flights, error_lines)
    """
    all_valid_flights = []
    all_error_lines = []
    
    dir_path = Path(dir_path)
    
    if not dir_path.is_dir():
        print(f"Error: '{dir_path}' is not a valid directory.")
        return [], []
    
    csv_files = sorted(dir_path.glob('*.csv'))
    
    if not csv_files:
        print(f"Warning: No CSV files found in '{dir_path}'")
        return [], []
    
    print(f"Found {len(csv_files)} CSV file(s) in '{dir_path}'")
    
    for csv_file in csv_files:
        print(f"Processing: {csv_file.name}")
        valid_flights, error_lines = parse_csv_file(csv_file)
        all_valid_flights.extend(valid_flights)
        all_error_lines.extend(error_lines)
    
    return all_valid_flights, all_error_lines


def save_results(valid_flights, error_lines, output_json_path='db.json'):
    """Save valid flights to JSON and errors to text file"""
    
    # Save valid flights to JSON
    try:
        with open(output_json_path, 'w', encoding='utf-8') as f:
            json.dump(valid_flights, f, indent=2, ensure_ascii=False)
        print(f"✓ Saved {len(valid_flights)} valid flight(s) to '{output_json_path}'")
    except Exception as e:
        print(f"Error saving JSON file: {e}")
    
    # Save errors to text file
    if error_lines:
        error_file = 'errors.txt'
        try:
            with open(error_file, 'w', encoding='utf-8') as f:
                for error in error_lines:
                    f.write(error + '\n')
            print(f"✓ Saved {len(error_lines)} error(s) to '{error_file}'")
        except Exception as e:
            print(f"Error saving errors file: {e}")
    else:
        print("✓ No errors found - all records valid!")


def main():
    """Main function to handle CLI arguments and orchestrate parsing"""
    
    parser = argparse.ArgumentParser(
        description='Flight Schedule Parser and Query Tool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python flight_parser.py -i data/db.csv
  python flight_parser.py -d data/flights/
  python flight_parser.py -i data/db.csv -o custom_output.json
        """
    )
    
    parser.add_argument('-i', '--input', 
                       help='Parse a single CSV file',
                       metavar='FILE')
    
    parser.add_argument('-d', '--directory',
                       help='Parse all CSV files in a folder',
                       metavar='DIR')
    
    parser.add_argument('-o', '--output',
                       help='Custom output path for valid flights JSON (default: db.json)',
                       default='db.json',
                       metavar='FILE')
    
    args = parser.parse_args()
    
    # Check if any input is provided
    if not args.input and not args.directory:
        parser.print_help()
        print("\nError: Please specify either -i (input file) or -d (directory)")
        return
    
    # Check if both are provided
    if args.input and args.directory:
        print("Error: Please specify either -i or -d, not both")
        return
    
    valid_flights = []
    error_lines = []
    
    # Parse based on input type
    if args.input:
        print(f"Parsing single file: {args.input}")
        valid_flights, error_lines = parse_csv_file(args.input)
    
    elif args.directory:
        print(f"Parsing directory: {args.directory}")
        valid_flights, error_lines = parse_directory(args.directory)
    
    # Save results
    save_results(valid_flights, error_lines, args.output)
    
    print(f"\n=== Summary ===")
    print(f"Valid flights: {len(valid_flights)}")
    print(f"Invalid records: {len(error_lines)}")


if __name__ == "__main__":
    main()

