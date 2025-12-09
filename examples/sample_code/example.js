/**
 * Sample JavaScript module for testing Code DNA analysis.
 *
 * This module demonstrates various JavaScript patterns and styles
 * that Code DNA can analyze and fingerprint.
 */

// ES6+ class syntax
class UserRepository {
    constructor() {
        this.users = new Map();
        this.nextId = 1;
    }

    createUser(username, email) {
        const user = {
            id: this.nextId++,
            username,
            email,
            isActive: true,
            createdAt: new Date(),
        };
        this.users.set(user.id, user);
        return user;
    }

    getUser(id) {
        return this.users.get(id) ?? null;
    }

    getAllUsers() {
        return [...this.users.values()];
    }

    updateUser(id, updates) {
        const user = this.users.get(id);
        if (!user) return null;

        Object.assign(user, updates);
        return user;
    }

    deleteUser(id) {
        return this.users.delete(id);
    }

    findByUsername(username) {
        for (const user of this.users.values()) {
            if (user.username === username) {
                return user;
            }
        }
        return null;
    }

    // Using array methods (functional style)
    getActiveUsers() {
        return this.getAllUsers().filter(user => user.isActive);
    }

    getUsernames() {
        return this.getAllUsers().map(user => user.username);
    }
}

// Arrow functions and async/await
const fetchUserData = async (userId) => {
    try {
        const response = await fetch(`/api/users/${userId}`);
        if (!response.ok) {
            throw new Error(`HTTP error: ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        console.error('Failed to fetch user:', error);
        return null;
    }
};

// Destructuring and spread operators
const processUserData = ({ username, email, ...rest }) => {
    return {
        displayName: username.toUpperCase(),
        contactEmail: email.toLowerCase(),
        metadata: { ...rest },
    };
};

// Template literals and computed properties
const createUserSummary = (user) => {
    const { username, email, isActive } = user;
    const status = isActive ? 'active' : 'inactive';

    return {
        [`user_${user.id}`]: {
            summary: `${username} (${email}) - ${status}`,
            timestamp: Date.now(),
        },
    };
};

// Higher-order functions
const withLogging = (fn) => {
    return (...args) => {
        console.log(`Calling ${fn.name} with args:`, args);
        const result = fn(...args);
        console.log(`Result:`, result);
        return result;
    };
};

// Promises and chaining
const processMultipleUsers = (userIds) => {
    return Promise.all(
        userIds.map(id => fetchUserData(id))
    )
    .then(users => users.filter(Boolean))
    .then(users => users.map(processUserData))
    .catch(error => {
        console.error('Batch processing failed:', error);
        return [];
    });
};

// Modern JavaScript features
const calculateStats = (numbers) => {
    if (!numbers?.length) {
        return { mean: 0, min: 0, max: 0, sum: 0 };
    }

    const sum = numbers.reduce((acc, n) => acc + n, 0);

    return {
        mean: sum / numbers.length,
        min: Math.min(...numbers),
        max: Math.max(...numbers),
        sum,
        count: numbers.length,
    };
};

// Export for module usage
export {
    UserRepository,
    fetchUserData,
    processUserData,
    createUserSummary,
    withLogging,
    processMultipleUsers,
    calculateStats,
};

// Example usage
const main = () => {
    const repo = new UserRepository();

    // Create users
    const alice = repo.createUser('alice', 'alice@example.com');
    const bob = repo.createUser('bob', 'bob@example.com');

    // Get active users
    const activeUsers = repo.getActiveUsers();
    console.log('Active users:', activeUsers.map(u => u.username));

    // Calculate stats
    const numbers = [1.5, 2.3, 4.7, 3.2, 5.1];
    const stats = calculateStats(numbers);
    console.log('Stats:', JSON.stringify(stats, null, 2));
};

main();
